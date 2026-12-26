"""E05 en memoria. Las operaciones de catálogo se simulan sin importar Spark."""
import ast
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock

from check_gold_snapshot import (
    MODEL, analytical_results, in_memory, local_session, project, read_notebook,
    reconcile, scalar, verify_keys, verify_money,
)


def fixture():
    db = local_session()
    with in_memory() as src:
        src.executescript("""
            INSERT INTO policies VALUES (1, 10000), (2, 12000);
            INSERT INTO invoices VALUES (11, 1, 'issued', '2024-02-29', '2024-03-02', 10000),
                                        (12, 1, 'issued', '2024-03-01', '2024-03-20', 12000);
            INSERT INTO payments VALUES (20, 11, 4000, '2024-03-01'), (21, 11, 6000, '2024-03-02');
            INSERT INTO claims VALUES (31, 1, 'approved', '2024-02-28', '2024-02-29', 10000),
                                      (32, 1, 'approved', '2024-02-28', '2024-02-29', 10000);
            INSERT INTO claim_assessments VALUES (41, 31, 'approved', '2024-03-01', 8000, 2000),
                                                 (42, 32, 'approved', '2024-03-01', 0, 2000);
            INSERT INTO claim_payments VALUES (51, 31, '2024-03-02', 8000), (52, 31, '2024-03-03', 0);
            INSERT INTO commissions VALUES (61, 1, 20, 'paid', '2024-03-05', 400, 10),
                                           (62, 1, 21, 'pending', '2024-03-05', 600, 10);
        """)
        reconcile(db, src)
        for name in ("invoices", "payments", "claims", "claim_assessments", "claim_payments", "commissions"):
            fields = [col[1] for col in src.execute(f"PRAGMA table_info({name})")]
            db.execute(f"CREATE TABLE silver.{name} (" + ",".join(fields) + ")")
            db.executemany(f"INSERT INTO silver.{name} VALUES (" + ",".join("?" for _ in fields) + ")",
                           src.execute(f"SELECT * FROM {name}"))
    src.close()
    db.executescript("""
        ALTER TABLE silver.payments ADD COLUMN method DEFAULT 'test';
        ALTER TABLE silver.claim_payments ADD COLUMN method DEFAULT 'test';
        CREATE TABLE silver.policy_categories(id, name);
        INSERT INTO silver.policy_categories VALUES (1, 'Auto');
        CREATE TABLE silver.policy_plans(id, name, category_id, max_coverage, min_premium);
        INSERT INTO silver.policy_plans VALUES (7,'A',1,100000,1000), (8,'B',1,200000,1000);
        CREATE TABLE silver.policies(id, plan_id, status, start_date, end_date, coverage, premium);
        INSERT INTO silver.policies VALUES (1,7,'active','2024-02-28','2024-04-01',100000,10000),
                                           (2,8,'active','2024-02-28','2024-04-01',200000,12000);
    """)
    project(db)
    return db


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.db = fixture()
        self.addCleanup(self.db.close)

    def test_grains(self):
        verify_keys(self.db)
        self.assertEqual({t: scalar(self.db, f"SELECT count(*) FROM gold.{t}") for t in MODEL["GRAINS"]},
                         dict.fromkeys(MODEL["GRAINS"], 2))

    def test_keys_independent_of_scan_order(self):
        self.db.execute("PRAGMA reverse_unordered_selects=ON")
        verify_keys(self.db)
        self.assertEqual(scalar(self.db, "SELECT plan_key FROM gold.dim_policy WHERE policy_key=1"), 7)

    def test_duplicate_receipt(self):
        self.db.execute("INSERT INTO gold.fact_payments SELECT * FROM gold.fact_payments LIMIT 1")
        with self.assertRaises(ValueError):
            verify_keys(self.db)

    def test_missing_payment(self):
        self.db.execute("DELETE FROM gold.fact_payments WHERE payment_id=20")
        with self.assertRaises(ValueError):
            verify_keys(self.db)

    def test_wrong_plan_even_if_both_keys_exist(self):
        self.db.execute("UPDATE gold.fact_invoices SET plan_key=8")
        with self.assertRaises(ValueError):
            verify_keys(self.db)

    def test_leap_day_and_calendar_extremes(self):
        self.assertEqual(scalar(self.db, "SELECT count(*) FROM gold.dim_date"), 34)
        self.assertEqual(scalar(self.db, "SELECT iso_weekday FROM gold.dim_date WHERE date_key=20240229"), 4)
        self.db.execute("DELETE FROM gold.dim_date WHERE date_key=20240315")
        with self.assertRaises(ValueError):
            verify_keys(self.db)

    def test_swapped_roles_inside_calendar(self):
        self.db.execute("UPDATE gold.fact_invoices SET issue_date_key=due_date_key")
        with self.assertRaises(ValueError):
            verify_keys(self.db)

    def test_same_total_wrong_document(self):
        verify_money(self.db)
        self.db.execute("UPDATE gold.fact_payments SET amount_paid=10000-amount_paid")
        with self.assertRaises(ValueError):
            verify_money(self.db)

    def test_months_are_independent(self):
        feb, mar, apr = analytical_results(self.db)[2]
        self.assertEqual((feb["billed_amount"], feb["received_amount"]), (10000, 0))
        self.assertEqual((mar["billed_amount"], mar["received_amount"]), (12000, 10000))
        self.assertEqual((apr["invoices"], apr["receipts"]), (0, 0))

    def test_invoice_rate_and_split_payments(self):
        k = analytical_results(self.db)[1][0]
        self.assertEqual((k["issued_invoices"], k["full_invoices"], k["without_receipt"], k["full_pct"]),
                         (2, 1, 1, 50))

    def test_no_invoices(self):
        self.db.execute("UPDATE gold.fact_invoices SET invoice_status='excluded'")
        self.assertIsNone(analytical_results(self.db)[1][0]["full_pct"])

    def test_claim_zero_movement_vs_missing(self):
        results = analytical_results(self.db)
        self.assertEqual(results[3][0]["approved_without_payment"], 1)
        self.assertEqual(results[4][0]["zero_amount_movements"], 1)
        self.assertEqual(results[4][0]["settlements"], 2)
        self.assertEqual(scalar(self.db, "SELECT sum(deductible) FROM gold.fact_claims"), 4000)

    def test_no_fanout_across_processes(self):
        busy, empty = analytical_results(self.db)[6]
        self.assertEqual((busy["issued_amount"], busy["received_amount"], busy["settled_amount"],
                          busy["commission_total"]), (22000, 10000, 8000, 1000))
        self.assertIsNone(empty["full_pct"])
        self.assertEqual(empty["issued_amount"], 0)

    def test_agent_and_currency(self):
        self.assertEqual(scalar(self.db, "SELECT count(*) FROM gold.fact_commissions "
                               "WHERE agent_check='NOT_EVALUABLE'"), 2)
        self.assertEqual(controls()["EVIDENCE_05"]["currency_status"], "UNSPECIFIED")


def controls():
    env = dict(MODEL, spark=Mock())
    for name in ("00_bronze_contract.py", "03_silver_contract.py", "03_silver_quality.py", "09_gold_controls.py"):
        tree = ast.parse(read_notebook(name))
        # Ejecutar funciones reales de planificación y las constantes que requieren.
        tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                     or isinstance(node, ast.ImportFrom) and not node.module.startswith("pyspark")
                     or isinstance(node, ast.Import)
                     or isinstance(node, ast.Assign) and node.targets[0].id in {
                         "CATALOG", "FILES", "SILVER", "GOLD", "RECON_05_SCHEMA", "SOURCE_ROWS_05", "EVIDENCE_05"}]
        exec(compile(tree, name, "exec"), env)
    return env


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.ns = controls()
        self.output = io.StringIO()
        redirect = redirect_stdout(self.output)
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)
        self.tables = {}
        self.ns.update(expected_gold=lambda: MODEL["ROWS_05"], guard_inputs=Mock(),
                       inspect_gold=lambda name, frame: self.tables.get(name),
                       create_gold=Mock(side_effect=self.create))

    def create(self, name, size):
        if name in self.tables:
            raise ValueError("Colisión")
        self.tables[name] = dict(rows=size, operation="CREATE TABLE AS SELECT", version=0, identity=name)

    def test_two_passes_then_validation(self):
        self.ns["run_gold_twice"]()
        self.assertEqual(self.ns["create_gold"].call_count, 8)
        self.assertEqual(self.ns["gold_pass"](True)[1], {"VALIDATED": 8})
        self.assertEqual(self.ns["create_gold"].call_count, 8)

    def test_partial_recovery(self):
        self.create("dim_date", 1277)
        self.assertEqual(self.ns["gold_pass"]()[1], {"SKIPPED": 1, "CREATED": 7})

    def test_read_only_incomplete(self):
        with self.assertRaises(ValueError):
            self.ns["gold_pass"](True)
        self.ns["create_gold"].assert_not_called()

    def test_late_conflict_prevents_publication(self):
        self.ns["inspect_gold"] = Mock(side_effect=[None] * 7 + [ValueError("Conflicto")])
        with self.assertRaises(ValueError):
            self.ns["gold_pass"]()
        self.ns["create_gold"].assert_not_called()

    def test_changed_snapshot_before_write(self):
        self.ns["guard_inputs"].side_effect = ValueError("Cambio de fuente")
        with self.assertRaises(ValueError):
            self.ns["gold_pass"]()
        self.ns["create_gold"].assert_not_called()

    def test_same_rows_different_column_names(self):
        rows = Mock()
        other = Mock()
        diff = rows.exceptAll.return_value
        diff.union.return_value.take.return_value = []
        self.ns["same_rows"](rows, other, "keys")
        diff.union.assert_called_once_with(other.exceptAll.return_value)

    def test_ctas_collision_cleans_only_temp_view(self):
        frame = Mock()
        spark = self.ns["spark"]
        spark.sql.side_effect = RuntimeError("already exists")
        controls_create = controls()
        controls_create["spark"] = spark
        with self.assertRaises(RuntimeError):
            controls_create["create_gold"]("dim_plan", frame)
        stmt = spark.sql.call_args.args[0]
        self.assertTrue(stmt.startswith("CREATE TABLE " + self.ns["GOLD"] + ".dim_plan USING DELTA AS SELECT"))
        spark.catalog.dropTempView.assert_called_once_with(frame.createTempView.call_args.args[0])

    def test_replaced_source_identity_is_rejected(self):
        env = controls()
        env["table_state"] = lambda name, rows: dict(version=0, rows=1, identity="changed")
        with self.assertRaises(ValueError):
            env["guard_inputs"]()


if __name__ == "__main__":
    unittest.main()
