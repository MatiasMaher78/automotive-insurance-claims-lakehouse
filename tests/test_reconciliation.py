"""Pruebas E04. SQL con SQLite en memoria y centavos enteros. Spark y Delta se simulan."""
import hashlib
import json
import re
import sqlite3
import unittest
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks"


def load_rules():
    scope = {}
    path = NB / "06_reconciliation_queries.py"
    exec(compile(path.read_text(encoding="utf-8-sig"), str(path), "exec"), scope)
    return scope


RULES = load_rules()
OUTPUTS = RULES["OUTPUTS"]


def cents(text):
    """Los fixtures expresan importes con un entero por centavo."""
    amount = Decimal(text)
    if not amount.is_finite() or amount.as_tuple().exponent < -2 or abs(amount) >= Decimal(10)**16:
        raise ValueError("Importe fuera del contrato")
    return int(amount * 100)


def fee_cents(product, places):
    # En pruebas, el producto de centavos y puntos está en centésimas de centavo.
    if product is None:
        return None
    if places != 2 or not isinstance(product, int):
        raise ValueError("La simulación requiere centavos enteros")
    return int((Decimal(product) / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def in_memory():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.create_function("date_add", 2, lambda d, n: (date.fromisoformat(d) + timedelta(days=n)).isoformat())
    db.create_function("round", 2, fee_cents)
    db.executescript("""
        CREATE TABLE policies(id INTEGER PRIMARY KEY, premium INTEGER);
        CREATE TABLE invoices(id INTEGER PRIMARY KEY, policy_id INTEGER, status TEXT,
                              issue_date TEXT, due_date TEXT, amount_due INTEGER);
        CREATE TABLE payments(id INTEGER PRIMARY KEY, invoice_id INTEGER, amount_paid INTEGER, date TEXT);
        CREATE TABLE claims(id INTEGER PRIMARY KEY, policy_id INTEGER, status TEXT,
                            incident_date TEXT, report_date TEXT, estimated_loss INTEGER);
        CREATE TABLE claim_assessments(id INTEGER PRIMARY KEY, claim_id INTEGER, status TEXT, date TEXT,
                                       approved INTEGER, deductible INTEGER);
        CREATE TABLE claim_payments(id INTEGER PRIMARY KEY, claim_id INTEGER, date TEXT, amount INTEGER);
        CREATE TABLE commissions(id INTEGER PRIMARY KEY, policy_id INTEGER, payment_id INTEGER,
                                 status TEXT, date TEXT, amount INTEGER, rate INTEGER);
    """)
    return db


def execute_query(db, name):
    # Un único adaptador de escala. Se ejercitan los mismos CTE, CASE, joins y agregados del notebook.
    key, _, sql, _ = OUTPUTS[name]
    if name == "commission_reconciliation":
        expr = RULES["RATE_EXPRESSION"]
        if expr != "p.amount_paid * CAST(c.rate AS DECIMAL(10,0)) / CAST(100 AS DECIMAL(3,0))":
            raise ValueError("Revisar expresión de comisión y conversión local")
        sql = sql.replace(expr, "p.amount_paid * c.rate")
    rows = db.execute(sql.format(silver="main")).fetchall()
    keys = [r[key] for r in rows]
    if len(keys) != len(set(keys)) or None in keys:
        raise ValueError("Grano alterado")
    return {r[key]: dict(r) for r in rows}


class FinancialRules(unittest.TestCase):
    def setUp(self):
        self.db = in_memory()
        self.addCleanup(self.db.close)
        self.db.execute("INSERT INTO policies VALUES (1, 10000), (2, 10000)")

    def invoice(self, key, *amounts):
        self.db.execute("INSERT INTO invoices VALUES (?, 1, 'issued', '2025-01-01', '2025-01-31', 10000)", (key,))
        for pos, value in enumerate(amounts):
            self.db.execute("INSERT INTO payments VALUES (?, ?, ?, '2025-01-31')",
                            (100 * key + pos, key, cents(value)))

    def claim(self, key, *amounts, status="approved", approved="80.00"):
        self.db.execute("INSERT INTO claims VALUES (?, 1, ?, '2025-01-01', '2025-01-02', 10000)", (key, status))
        self.db.execute("INSERT INTO claim_assessments VALUES (?, ?, ?, '2025-01-04', ?, 2000)",
                        (key, key, status, cents(approved)))
        for pos, value in enumerate(amounts):
            self.db.execute("INSERT INTO claim_payments VALUES (?, ?, '2025-01-07', ?)",
                            (100 * key + pos, key, cents(value)))

    def commission(self, key, payment=100, policy=1, amount="10.00", rate=10, status="paid"):
        self.db.execute("INSERT INTO commissions VALUES (?, ?, ?, ?, '2025-02-03', ?, ?)",
                        (key, policy, payment, status, cents(amount), rate))

    def test_invoice_grain_conservation_and_states(self):
        self.invoice(1, "30.10", "69.90")
        self.invoice(2)
        self.invoice(3, "68.23")
        self.invoice(4, "100.01")
        self.invoice(5, "0")
        rows = execute_query(self.db, "invoice_reconciliation")
        self.assertEqual([rows[k]["collection_state"] for k in range(1, 6)],
                         ["FULL", "NO_PAYMENT", "PARTIAL", "EXCESS", "ZERO_RECEIPT"])
        self.assertEqual(rows[1]["payment_count"], 2)
        self.assertEqual(rows[2]["invoice_status"], "issued")
        self.assertEqual(rows[2]["balance_difference"], 10000)
        self.assertEqual(rows[3]["balance_difference"], 3177)
        self.assertEqual(rows[4]["balance_difference"], -1)
        self.assertEqual(sum(r["amount_due"] for r in rows.values()), 50000)
        self.assertEqual(sum(r["collected_amount"] for r in rows.values()),
                         self.db.execute("SELECT sum(amount_paid) FROM payments").fetchone()[0])

    def test_payment_date_and_due_date(self):
        self.invoice(1, "100")
        self.invoice(2, "100")
        self.db.execute("UPDATE payments SET date='2025-02-01' WHERE invoice_id=2")
        rows = execute_query(self.db, "invoice_reconciliation")
        self.assertFalse(rows[1]["outside_window"])
        self.assertTrue(rows[2]["outside_window"])

    def test_approved_absent_is_distinct_from_zero(self):
        self.claim(1)
        self.claim(2, "0", approved="0")
        self.claim(3, approved="0")
        rows = execute_query(self.db, "claim_reconciliation")
        self.assertEqual(rows[1]["settlement_state"], "APPROVED_WITHOUT_PAYMENT")
        self.assertIsNone(rows[1]["approval_difference"])
        self.assertEqual(rows[2]["settlement_state"], "MATCHED")
        self.assertEqual(rows[2]["payment_count"], 1)
        self.assertEqual(rows[3]["payment_count"], 0)

    def test_claim_split_no_double_deductible(self):
        self.claim(1, "25.05", "54.95")
        self.claim(2, "30")
        self.claim(3, "80.01")
        rows = execute_query(self.db, "claim_reconciliation")
        self.assertEqual(rows[1]["paid_amount"], 8000)
        self.assertEqual(rows[1]["deductible"], 2000)
        self.assertEqual(rows[1]["approval_difference"], 0)
        self.assertEqual(rows[2]["approval_difference"], 5000)
        self.assertEqual(rows[3]["approval_difference"], -1)
        self.assertEqual(sum(r["paid_amount"] for r in rows.values()), 19001)

    def test_denied_payment_is_a_discrepancy(self):
        self.claim(1, "1", status="denied", approved="0")
        row = execute_query(self.db, "claim_reconciliation")[1]
        self.assertEqual(row["settlement_state"], "PAYMENT_NOT_APPROVED")
        self.assertIsNone(row["approval_difference"])

    def test_multiple_assessments_cannot_multiply_money(self):
        self.claim(1, "80")
        self.db.execute("INSERT INTO claim_assessments SELECT 2, claim_id, status, date, approved, "
                        "deductible FROM claim_assessments WHERE id=1")
        with self.assertRaisesRegex(ValueError, "Grano"):
            execute_query(self.db, "claim_reconciliation")

    def test_commission_link_policy_and_non_evaluable(self):
        self.invoice(1, "100")
        self.commission(1)
        self.commission(2, policy=2)
        self.commission(3, payment=999)
        self.commission(4, amount="10.01", status="pending")
        self.commission(5, rate=None)
        rows = execute_query(self.db, "commission_reconciliation")
        self.assertEqual(rows[1]["amount_state"], "MATCHED")
        self.assertEqual(rows[1]["agent_check"], "NOT_EVALUABLE")
        self.assertEqual(rows[2]["link_state"], "POLICY_MISMATCH")
        self.assertEqual(rows[3]["link_state"], "MISSING_PAYMENT")
        for key in (2, 3, 5):
            self.assertEqual(rows[key]["amount_state"], "NOT_EVALUABLE")
            self.assertIsNone(rows[key]["commission_difference"])
        self.assertEqual(rows[4]["commission_difference"], 1)
        self.assertEqual(rows[4]["commission_status"], "pending")
        self.assertEqual(rows[1]["commissions_on_payment"], 4)
        self.assertEqual(len(rows), 5)

    def test_precision_and_documented_rounding(self):
        self.invoice(1, "35.05")
        self.commission(1, amount="3.51")
        result = execute_query(self.db, "commission_reconciliation")[1]
        self.assertEqual(result["expected_amount"], 351)
        self.assertEqual(result["commission_difference"], 0)
        self.assertEqual(fee_cents(-35050, 2), -351)
        self.assertEqual(cents("9999999999999999.99"), 999999999999999999)
        for value in ("0.001", "10000000000000000", "NaN"):
            with self.assertRaises(ValueError):
                cents(value)
        self.assertEqual(cents("0.1") + cents("0.2"), 30)

    def test_zero_approval_and_paid_dates(self):
        self.claim(1, "0.00", approved="0")
        self.db.execute("UPDATE claim_payments SET date='2025-01-03'")
        result = execute_query(self.db, "claim_reconciliation")[1]
        self.assertEqual(result["settlement_state"], "MATCHED")
        self.assertTrue(result["payment_before_assessment"])

    def test_receipt_over_due_and_net_negative(self):
        self.invoice(1, "101.00")
        self.invoice(2, "-1.01")
        self.invoice(3, "0.10", "0.20")
        result = execute_query(self.db, "invoice_reconciliation")
        self.assertEqual(result[1]["balance_difference"], -100)
        self.assertEqual(result[2]["collection_state"], "NEGATIVE_TOTAL")
        self.assertEqual(result[3]["collected_amount"], 30)

    def test_missing_invoice_policy_and_early_commission(self):
        self.invoice(1, "100")
        self.commission(1)
        self.commission(2, payment=301)
        self.commission(3, policy=999)
        self.db.execute("INSERT INTO payments VALUES (301,404,10000,'2025-02-07')")
        result = execute_query(self.db, "commission_reconciliation")
        self.assertEqual(result[2]["link_state"], "MISSING_INVOICE")
        self.assertTrue(result[2]["commission_before_payment"])
        self.assertEqual(result[3]["link_state"], "MISSING_POLICY")
        self.assertIsNone(result[3]["expected_amount"])
        self.assertEqual(result[3]["amount_state"], "NOT_EVALUABLE")

    def test_policy_payment_chain_independent_from_amount(self):
        self.invoice(1, "40", "60")
        self.commission(1, payment=101, amount="6")
        self.commission(2, payment=101, amount="5.99")
        result = execute_query(self.db, "commission_reconciliation")
        self.assertEqual(result[1]["payment_base"], 6000)
        self.assertEqual(result[1]["expected_amount"], 600)
        self.assertEqual(result[2]["amount_state"], "BELOW_EXPECTED")
        self.assertEqual(result[2]["commission_difference"], -1)
        self.assertEqual(result[2]["commissions_on_payment"], 2)

    def test_unknown_currency_and_protection(self):
        for _, _, sql, _ in OUTPUTS.values():
            self.assertNotRegex(sql.lower(), r"\b(usd|eur|ars|vehicles|float|double)\b")
        self.assertIn('F.lit("UNSPECIFIED")', (NB / "06_reconciliation_controls.py").read_text())


def controls(spark):
    def check(ok, message):
        if not ok:
            raise ValueError(message)

    scope = dict(RULES, spark=spark, F=Mock(), CATALOG="automotive_insurance", check=check,
                 snapshot_hash=lambda obj: hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest())
    path = NB / "06_reconciliation_controls.py"
    # Importar las funciones reales sin requerir la instalación de PySpark.
    code = path.read_text(encoding="utf-8-sig").replace("from pyspark.sql import functions as F", "")
    exec(compile(code, str(path), "exec"), scope)
    return scope


class PublicationTests(unittest.TestCase):
    def setUp(self):
        output = redirect_stdout(StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__, None, None, None)
        self.spark = Mock()
        self.env = controls(self.spark)
        self.tables = {}
        self.frames = {t: Mock() for t in OUTPUTS}
        self.env.update(silver_guard=Mock(), expected_outputs=Mock(return_value=self.frames),
                        inspect_reconciliation=self.inspect)
        self.spark.sql.side_effect = self.create
        self.run = self.env["reconciliation_pass"]

    def inspect(self, table, frame):
        if table in self.tables and self.tables[table] is None:
            raise ValueError("Conflicto")
        return self.tables.get(table)

    def create(self, query):
        match = re.fullmatch(r"CREATE TABLE automotive_insurance\.reconciliation\.(\w+) "
                             r"USING DELTA AS SELECT \* FROM (\w+)", query)
        self.assertIsNotNone(match, query)
        table, view = match.groups()
        self.assertNotIn(table, self.tables)
        self.frames[table].createTempView.assert_called_with(view)
        self.tables[table] = dict(version=0, identity=table, rows=1, operation="CTAS")
        return Mock()

    def test_only_three_exclusive_creations_and_read_only(self):
        self.env["run_reconciliation_twice"]()
        results, actions = self.run(read_only=True)
        self.assertEqual(results, self.tables)
        self.assertEqual(actions, {"VALIDATED": 3})
        self.assertEqual(self.spark.sql.call_count, 3)
        self.assertEqual(self.spark.catalog.dropTempView.call_count, 3)
        with self.assertRaises(ValueError):
            self.env["destination"]("silver.payments")

    def test_conflict_in_last_table_blocks_every_ctas(self):
        self.tables[list(OUTPUTS)[-1]] = None
        with self.assertRaisesRegex(ValueError, "Conflicto"):
            self.run()
        self.spark.sql.assert_not_called()

    def test_resume_partial_creation_and_temp_cleanup(self):
        def stop_early(query):
            if self.tables:
                raise RuntimeError("corte")
            return self.create(query)
        self.spark.sql.side_effect = stop_early
        with self.assertRaisesRegex(RuntimeError, "corte"):
            self.run()
        self.assertEqual(self.spark.catalog.dropTempView.call_count, 2)
        self.assertEqual(len(self.tables), 1)
        with self.assertRaises(ValueError):
            self.run(read_only=True)
        first = next(iter(self.tables.values()))
        self.spark.sql.side_effect = self.create
        _, actions = self.run()
        self.assertEqual(actions, {"SKIPPED": 1, "CREATED": 2})
        self.assertIs(first, next(iter(self.tables.values())))

    def test_changed_snapshot_blocks_publication(self):
        self.env["silver_guard"].side_effect = ValueError("snapshot")
        with self.assertRaisesRegex(ValueError, "snapshot"):
            self.run()
        self.spark.sql.assert_not_called()

    def test_double_counted_total_blocks_gate(self):
        table = "invoice_reconciliation"
        target = Mock()
        def field(name, kind):
            col = Mock()
            col.name = name
            col.dataType.simpleString.return_value = kind
            return col
        target.schema.fields = [field("amount_due", "decimal(18,2)"), field("collected_amount", "decimal(28,2)")]
        target.agg.return_value.first.return_value = {"amount_due": Decimal("200.00")}
        header = Mock()
        header.agg.return_value.first.return_value = [Decimal("100.00")]
        self.env["check_grain"] = Mock()
        with self.assertRaisesRegex(ValueError, "técnico"):
            self.env["check_conservation"](table, target, {"invoices": header})

    def test_version_change_fails(self):
        self.env["reconciliation_pass"] = Mock(side_effect=[
            ({"test": {"version": 0}}, Counter(CREATED=3)),
            ({"test": {"version": 1}}, Counter(SKIPPED=3))])
        with self.assertRaises(ValueError):
            self.env["run_reconciliation_twice"]()

    def test_evidence_and_notebook_cells(self):
        report = (ROOT / "docs/silver_review_03.md").read_text(encoding="utf-8-sig")
        self.assertIn("E03_FINGERPRINT = " + self.env["APPROVED_SILVER"], report)
        for path in NB.glob("*reconciliation*.py"):
            text = path.read_text(encoding="utf-8-sig")
            for part in text.split("# COMMAND ----------"):
                compile(part, str(path), "exec")
            for target in re.findall(r"%run \./(\w+)", text):
                self.assertTrue((NB / (target + ".py")).is_file())
            self.assertNotRegex(text.lower(), r"\b(?:overwrite|insert into|merge into|drop table|saveastable)\b")
        self.assertNotIn("bronze.", (NB / "06_reconciliation_queries.py").read_text())
        self.assertNotIn("vehicles", " ".join(spec[2] for spec in OUTPUTS.values()))
        ddl = (NB / "06_reconciliation_setup.sql").read_text()
        self.assertEqual("\n".join(x for x in ddl.splitlines() if not x.startswith("--")).strip(),
                         "CREATE SCHEMA IF NOT EXISTS automotive_insurance.reconciliation;")


if __name__ == "__main__":
    unittest.main()
