"""Pruebas de Bronze a Silver con la biblioteca estándar. No ejecutan Spark."""
import ast
import csv
import hashlib
import json
import re
import unittest
from contextlib import redirect_stdout
from datetime import date
from decimal import Decimal
from io import StringIO
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks"


def shared_environment():
    env = {"spark": Mock(), "F": Mock()}
    for name in ("00_bronze_contract", "03_silver_contract", "03_silver_quality"):
        path = NB / (name + ".py")
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        tree.body = [node for node in tree.body
                     if not (isinstance(node, ast.ImportFrom) and node.module.startswith("pyspark"))]
        exec(compile(tree, str(path), "exec"), env)
    return env


class Scalar:
    """Emula solo las operaciones de columna de bad_value, con un cast de referencia."""

    def __init__(self, value):
        self.value = value

    def rlike(self, pattern):
        return Scalar(re.search(pattern.replace(r"\z", r"\Z"), self.value or "") is not None)

    def isin(self, *values):
        return Scalar(self.value in values)

    def isNull(self):
        return Scalar(self.value is None)

    def cast(self, kind):
        assert kind == "string"
        return Scalar(str(self.value))

    def eqNullSafe(self, other):
        return Scalar(self.value == other.value)

    def __invert__(self):
        return Scalar(not self.value)

    def __or__(self, other):
        return Scalar(self.value or other.value)


def reference_cast(value, kind):
    try:
        if value is None or kind == "STRING":
            return value
        if kind == "DATE":
            return date.fromisoformat(value)
        if kind == "DECIMAL(18,2)":
            return Decimal(value).quantize(Decimal("0.01"))
        number = int(value)
        bits = 63 if kind == "BIGINT" else 31
        return number if -(2**bits) <= number < 2**bits else None
    except (ValueError, ArithmeticError):
        return None


class LocalSilver(unittest.TestCase):
    def setUp(self):
        self.env = shared_environment()
        self.log = StringIO()
        capture = redirect_stdout(self.log)
        capture.__enter__()
        self.addCleanup(capture.__exit__, None, None, None)

    def invalid(self, value, kind, table="claims", column="status"):
        typed = reference_cast(value, kind)
        return self.env["bad_value"](table, column, kind, Scalar(value), Scalar(typed)).value

    def test_contract_and_e02_reference(self):
        self.env["check_contract"]()
        report = (ROOT / "reports/bronze_validation_02.md").read_text(encoding="utf8")
        self.assertIn(self.env["APPROVED_BRONZE"], report)

    def test_prepared_contract_integration(self):
        summary = ROOT / "reports/insurance_v2_100k.json"
        if not summary.exists():
            self.skipTest("Control opcional con archivos locales de E01 ausentes")
        self.assertEqual(hashlib.sha256(summary.read_bytes()).hexdigest(), self.env["REPORT_SHA256"])
        expected = json.loads(summary.read_bytes())["output_tables"]
        for t, spec in expected.items():
            self.assertEqual(spec["schema"], self.env["SCHEMAS"][t])
            self.assertEqual(spec["foreign_keys"], self.env["REFERENCES"][t])
            path = ROOT / "data/prepared/insurance_v2_100k_auto" / (t + ".csv")
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), self.env["FILES"][t]["sha256"])
            with path.open(encoding="utf8", newline="") as stream:
                reader = csv.reader(stream, strict=True)
                self.assertEqual(next(reader), list(spec["schema"]))
                rows = list(reader)
                self.assertEqual(len(rows), spec["rows"])
                self.assertEqual(self.env["rows_digest"](rows), self.env["ROW_DIGESTS"][t])
                for row in rows:
                    for raw, (column, kind) in zip(row, spec["schema"].items(), strict=True):
                        if self.invalid(raw, kind, t, column):
                            self.fail(f"Formato incompatible en {t}.{column}")


    def test_cast_and_invalid_calendar(self):
        for value, kind in [("2024-02-29", "DATE"), ("15", "INT"), ("9223372036854775807", "BIGINT"),
                            ("approved", "STRING")]:
            self.assertFalse(self.invalid(value, kind))
        for value, kind in [("2025-02-29", "DATE"), ("20250101", "DATE"), ("1a", "BIGINT"),
                            ("2147483648", "INT"), ("9223372036854775808", "BIGINT"),
                            ("001", "BIGINT"), ("APPROVED", "STRING")]:
            self.assertTrue(self.invalid(value, kind))
        self.env["convert"]("date", "DATE")
        self.env["F"].expr.assert_called_once_with("try_cast(`date` AS DATE)")

    def test_precision_and_scale_before_rounding(self):
        for value in ("0", "2.4", "-3.25", "9999999999999999.99"):
            self.assertFalse(self.invalid(value, "DECIMAL(18,2)"))
        for value in ("0.001", "1.230", "10000000000000000", "1e2", "1,25", "NaN", "2.20\n"):
            self.assertTrue(self.invalid(value, "DECIMAL(18,2)"), value)

    def test_severity_and_findings(self):
        dq = self.env["Quality"]()
        for key, count in self.env["BASELINES"].items():
            dq.finding(key, count)
            dq.finding(key, count + 1)
        dq.gate()
        self.assertIn("WARNING", self.log.getvalue())
        self.assertIn("INFO", self.log.getvalue())
        dq.metric("ERROR", "pk", 1)
        with self.assertRaisesRegex(ValueError, "pk"):
            dq.gate()

    def test_nulls_empty_values_and_duplicates(self):
        table = "vehicles"
        n = self.env["FILES"][table]["rows"]
        for value in (None, "", "  "):
            self.assertTrue(self.invalid(value, "DATE"))
        stats = dict.fromkeys([prefix + c for c in self.env["SCHEMAS"][table]
                               for prefix in ("invalid_", "empty_")], 0)
        for change in ({}, {"keys": n - 1}, {"empty_model": 1}, {"bad_meta": 1},
                       {"batches": 2}, {"rows": n - 1}, {"invalid_value": 1}):
            row = dict(stats, rows=n, keys=n, batches=1, bad_meta=0)
            row.update(change)
            dq = self.env["Quality"]()
            self.env["evaluate_stats"](table, row, dq)
            if change:
                with self.assertRaises(ValueError, msg=str(change)):
                    dq.gate()
            else:
                dq.gate()

    def test_orphans_block_gate(self):
        parent, child = Mock(), Mock()
        keys = child.select.return_value
        keys.join.return_value.count.return_value = 1
        with patch.dict(self.env, REFERENCES={"vehicles": {"policy_id": "policies.id"}}):
            dq = self.env["Quality"]()
            self.env["check_relations"]({"policies": parent, "vehicles": child}, dq)
            keys.join.assert_called_once_with(parent.select.return_value, ["policy_id"], "left_anti")
            with self.assertRaisesRegex(ValueError, "vehicles.policy_id.orphans"):
                dq.gate()

    def test_snapshot_hash_matches_bronze_algorithm(self):
        results = {t: dict(rows=s["rows"], version=0, operation="CTAS", identity=t)
                   for t, s in self.env["FILES"].items()}
        output = StringIO()
        with redirect_stdout(output):
            self.env["evidence"](results)
        self.assertIn(self.env["snapshot_hash"](results), output.getvalue())
        with patch.dict(self.env, APPROVED_BRONZE=self.env["snapshot_hash"](results)):
            self.env["check_snapshot"](results)
            results["claims"]["version"] = 1
            with self.assertRaises(ValueError):
                self.env["check_snapshot"](results)

    def test_identity_and_multiplicity(self):
        digest = self.env["rows_digest"]
        self.assertEqual(digest([("1",), ("2",)]), digest([("2",), ("1",)]))
        self.assertNotEqual(digest([("1",), ("2",)]), digest([("2",), ("2",)]))
        with self.assertRaises(ValueError):
            self.env["check_snapshot"]({t: {"version": 1} for t in self.env["FILES"]})

    def test_schema_and_content_conflicts(self):
        actual = Mock()
        self.env["spark"].catalog.tableExists.return_value = True
        self.env["spark"].table.return_value = actual
        frame = Mock()
        frame.exceptAll.return_value.unionByName.return_value.take.return_value = [object()]
        with patch.dict(self.env, table_state=Mock(return_value={}), check_schema=Mock()):
            with self.assertRaisesRegex(ValueError, "contenido"):
                self.env["inspect_silver"]("claims", frame)
            frame.exceptAll.assert_called_once_with(actual)
            actual.exceptAll.assert_called_once_with(frame)
        with self.assertRaisesRegex(ValueError, "Esquema"):
            self.env["check_schema"](Mock(schema=Mock(fields=[])), {"id": "BIGINT"}, "claims")


class SimulatedDelivery(unittest.TestCase):
    def setUp(self):
        self.env = shared_environment()
        self.frames = {t: Mock() for t in self.env["FILES"]}
        self.dest = {}
        self.env.update(prepare_silver=Mock(return_value=self.frames), bronze_state=Mock(),
                        inspect_silver=self.inspect, print=Mock())
        self.spark = self.env["spark"]
        self.spark.sql.side_effect = self.create
        self.run = self.env["silver_pass"]

    def inspect(self, table, frame):
        if table in self.dest and self.dest[table] is None:
            raise ValueError("conflicto")
        return self.dest.get(table)

    def create(self, query):
        match = re.fullmatch(r"CREATE TABLE ([\w.]+) USING DELTA AS SELECT \* FROM (\w+)", query)
        self.assertIsNotNone(match, query)
        dest, view = match.groups()
        table = dest.split(".")[-1]
        self.assertEqual(dest, self.env["silver_name"](table))
        self.assertNotIn(table, self.dest)
        self.frames[table].createTempView.assert_called_with(view)
        self.dest[table] = dict(rows=self.env["FILES"][table]["rows"], version=0, operation="CREATE TABLE AS SELECT", identity=table)
        return Mock()

    def test_idempotent_and_read_only(self):
        self.env["run_silver_twice"]()
        self.assertEqual(self.spark.sql.call_count, 10)
        self.assertEqual(self.spark.catalog.dropTempView.call_count, 10)
        results, counts = self.run(read_only=True)
        self.assertEqual(counts, {"VALIDATED": 10})
        self.assertEqual(results, self.dest)
        self.assertEqual(self.spark.sql.call_count, 10)

    def test_partial_resume(self):
        def interrupt(query):
            if len(self.dest) == 3:
                raise RuntimeError("corte")
            return self.create(query)
        self.spark.sql.side_effect = interrupt
        with self.assertRaisesRegex(RuntimeError, "corte"):
            self.run()
        self.assertEqual(self.spark.catalog.dropTempView.call_count, 4)
        previous = dict(self.dest)
        self.assertEqual(len(previous), 3)
        self.spark.sql.side_effect = self.create
        _, actions = self.run()
        self.assertEqual(actions, {"CREATED": 7, "SKIPPED": 3})
        self.assertTrue(all(self.dest[t] is state for t, state in previous.items()))

    def test_read_only_refuses_partial(self):
        with self.assertRaisesRegex(ValueError, "incompleto"):
            self.run(read_only=True)
        self.spark.sql.assert_not_called()

    def test_last_conflict_before_any_write(self):
        self.dest[next(reversed(self.frames))] = None
        with self.assertRaisesRegex(ValueError, "conflicto"):
            self.run()
        self.spark.sql.assert_not_called()

    def test_critical_error_blocks_ddl(self):
        dq = self.env["Quality"]()
        dq.metric("ERROR", "cast", 1)
        self.env["prepare_silver"].side_effect = dq.gate
        with self.assertRaisesRegex(ValueError, "cast"):
            self.run()
        self.spark.sql.assert_not_called()

    def test_second_pass_version_change_is_rejected(self):
        self.env["silver_pass"] = Mock(side_effect=[
            ({"claims": {"version": 0}}, {"CREATED": 10, "SKIPPED": 0}), ({"claims": {"version": 1}}, {"SKIPPED": 10, "CREATED": 0})])
        with self.assertRaisesRegex(ValueError, "segunda pasada"):
            self.env["run_silver_twice"]()


if __name__ == "__main__":
    unittest.main()
