"""E06 · Contratos locales de configuración, sonda y evidencia sintética."""
import ast
from contextlib import closing, redirect_stdout
from graphlib import TopologicalSorter, CycleError
import io
import json
import re
import sqlite3
from types import SimpleNamespace
import unittest

from jobs.check_evidence import MAIN, ROOT, baseline, inventory_sql, literal, verify_output

NB = ROOT / "notebooks"
LAB = MAIN.with_name("automotive_insurance_recovery_lab.json")
CHAIN = ("bronze_ingestion", "silver_ingestion", "financial_reconciliation", "gold_ingestion", "final_validation")
LAB_CHAIN = ("start", "controlled_failure", "downstream_validation")
PROBE = "13_recovery_probe"
ENTRIES = ("01_bronze_ingestion", "04_silver_ingestion", "07_reconciliation_ingestion",
           "10_gold_ingestion", "11_gold_validation")


def source(stem):
    return (NB / (stem + ".py")).read_text(encoding="utf-8-sig")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def graph(tasks):
    edges = {t["task_key"]: tuple(e["task_key"] for e in t.get("depends_on", [])) for t in tasks}
    if len(edges) != len(tasks) or any(key not in edges for parents in edges.values() for key in parents):
        raise ValueError("Clave repetida o dependencia inexistente")
    return tuple(TopologicalSorter(edges).static_order())


class JobContracts(unittest.TestCase):
    def setUp(self):
        self.main, self.lab = load(MAIN), load(LAB)

    def test_exact_linear_graphs(self):
        for job, chain in [(self.main, CHAIN), (self.lab, LAB_CHAIN)]:
            self.assertEqual(graph(job["tasks"]), chain)
            for index, task in enumerate(job["tasks"]):
                expected = [{"task_key": chain[index - 1]}] if index else []
                self.assertEqual(task.get("depends_on", []), expected)
                self.assertEqual(task["run_if"], "ALL_SUCCESS")

    def test_cycle_is_rejected(self):
        tasks = self.main["tasks"]
        tasks[0]["depends_on"] = [{"task_key": "final_validation"}]
        with self.assertRaises(CycleError):
            graph(tasks)

    def test_missing_parent_and_duplicate_are_rejected(self):
        tasks = self.lab["tasks"]
        for invalid in (tasks[1:], tasks + tasks[:1]):
            with self.assertRaises(ValueError):
                graph(invalid)

    def test_manual_single_run_and_no_queue(self):
        for path in (MAIN, LAB):
            job = load(path)
            self.assertEqual(job["name"], path.stem)
            self.assertEqual(job["max_concurrent_runs"], 1)
            self.assertEqual(job["queue"], {"enabled": False})
            self.assertFalse({"trigger", "schedule", "continuous", "git_source", "run_as"} & job.keys())
            self.assertNotRegex(json.dumps(job), r"(?i)/users/|https?://|@|token|password|secret|cluster_id")

    def test_serverless_and_time_budgets(self):
        for job in (self.main, self.lab):
            self.assertNotIn("job_clusters", job)
            budget = 0
            for task in job["tasks"]:
                self.assertFalse({"existing_cluster_id", "new_cluster", "job_cluster_key", "libraries"} & task.keys())
                self.assertEqual([k for k in task if k.endswith("_task")], ["notebook_task"])
                self.assertEqual(task["notebook_task"]["source"], "WORKSPACE")
                self.assertGreater(task["timeout_seconds"], 0)
                budget += (1 + task["max_retries"]) * task["timeout_seconds"]
                budget += task.get("min_retry_interval_millis", 0) // 1000
            self.assertGreater(job["timeout_seconds"], budget)

    def test_bounded_retries(self):
        for job in (self.main, self.lab):
            for task in job["tasks"]:
                self.assertIs(task["disable_auto_optimization"], True)
                self.assertIs(task["retry_on_timeout"], False)
                expected = int(task["task_key"] == "final_validation")
                self.assertEqual(task["max_retries"], expected)
                self.assertEqual(task.get("min_retry_interval_millis", 0), 120000 * expected)

    def test_entrypoints_and_relative_imports(self):
        base = "/Workspace/Shared/automotive_insurance/notebooks/"
        for job, stems in ((self.main, ENTRIES), (self.lab, [PROBE] * 3)):
            for task, stem in zip(job["tasks"], stems, strict=True):
                self.assertEqual(task["notebook_task"]["notebook_path"], base + stem)
                body = source(stem)
                self.assertTrue(body.startswith("# Databricks notebook source"))
                for dep in re.findall(r"(?m)^# MAGIC %run (.+)$", body):
                    self.assertRegex(dep, r"^\./(?:00|03|06|09)_\w+$")
                    self.assertTrue(source(dep[2:]).startswith("# Databricks notebook source"))

    def test_existing_controls_and_read_only_end(self):
        for stem in ENTRIES[:-1]:
            self.assertRegex(source(stem).strip(), r"(?m)^run_\w+_twice\(\)$")
        validation = source(ENTRIES[-1])
        self.assertIn("read_only=True", validation)
        self.assertIn("E05_VALIDATION_OK 8 VALIDATED", validation)
        self.assertNotIn("inject_failure", json.dumps(self.main))

    def test_no_destructive_sql_or_dynamic_writes_in_workflow(self):
        for stem in ENTRIES:
            body = source(stem)
            dependencies = re.findall(r"(?m)^# MAGIC %run ./(\w+)", body)
            code = "\n".join([body, *map(source, dependencies)])
            self.assertNotRegex(code, r"(?i)\b(?:drop\s+(?:table|schema|database)|truncate\s+table|"
                                      r"delete\s+from|merge\s+into|insert\s+(?:into|overwrite)|"
                                      r"create\s+or\s+replace\s+table)\b|\.write(?:To|Stream)?\b|"
                                      r"\.saveAsTable\(|\.insertInto\(")
            # El historial también contiene el nombre de la operación CTAS como literal.
            statements = re.findall(r'(?i)CREATE TABLE (?!AS SELECT")[^"\n]*', code)
            self.assertTrue(statements)
            for statement in statements:
                self.assertIn("USING DELTA AS SELECT", statement)

    def test_inventory_query_covers_all_physical_tables(self):
        query = inventory_sql()
        self.assertNotRegex(query, r"(?i)\b(?:CREATE|DROP|ALTER|UPDATE|DELETE|INSERT|MERGE|TRUNCATE|REPLACE)\b")
        names = re.findall(r"FROM automotive_insurance\.(\w+)\.(\w+)", query)
        self.assertEqual(len(set(names)), 31)
        counts, _ = baseline()
        expected = {(schema, table) for schema, layer in
                    zip(("bronze", "silver", "reconciliation", "gold"), counts, strict=True) for table in layer}
        self.assertEqual(set(names), expected)
        # Simular un catálogo sin metadatos y un conteo incorrecto por objeto.
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE objects(table_schema, table_name, table_type, data_source_format)")
            materialized = query.replace("automotive_insurance.information_schema.tables", "objects")
            materialized = re.sub(r"FROM automotive_insurance\.\w+\.\w+", "FROM (SELECT 1)", materialized)
            rows = db.execute(materialized).fetchall()
            self.assertEqual(len(rows), 31)
            self.assertEqual(sum(r[2] for r in rows), 254323)
            self.assertEqual({row[-1] for row in rows}, {"REVIEW"})

    def test_approved_dependencies(self):
        counts, approved = baseline()
        self.assertEqual([len(t) for t in counts], [10, 10, 3, 8])
        self.assertEqual([sum(t.values()) for t in counts], [73434, 73434, 36395, 71060])
        self.assertEqual(sum(sum(t.values()) for t in counts), 254323)
        self.assertEqual(literal("03_silver_contract.py", "APPROVED_BRONZE"), approved["E02"])
        self.assertEqual(literal("06_reconciliation_controls.py", "APPROVED_SILVER"), approved["E03"])
        self.assertEqual(literal("09_gold_model.py", "SILVER_05"), approved["E03"])
        self.assertEqual(literal("09_gold_model.py", "RECON_05"), approved["E04"])
        self.assertEqual(len(set(approved.values())), 4)


class ProbeTests(unittest.TestCase):
    def test_isolated_task_parameters(self):
        job = load(LAB)
        self.assertEqual(job["parameters"], [{"name": "inject_failure", "default": "false"}])
        for task in job["tasks"]:
            self.assertEqual(task["notebook_task"]["base_parameters"], {"stage": task["task_key"]})
        self.assertNotIn("parameters", load(MAIN))

    def test_only_widget_reads_and_stdout(self):
        tree = ast.parse(source(PROBE))
        for node in ast.walk(tree):
            self.assertNotIsInstance(node, (ast.Import, ast.ImportFrom))
            if isinstance(node, ast.Call):
                self.assertIn(ast.unparse(node.func), {"dbutils.widgets.get", "RuntimeError", "ValueError", "print"})
            if isinstance(node, ast.Name):
                self.assertIn(node.id, {"dbutils", "stage", "flag", "RuntimeError", "ValueError", "print"})

    def execute(self, stage, flag):
        params = {"stage": stage, "inject_failure": flag}
        dbutils = SimpleNamespace(widgets=SimpleNamespace(get=params.__getitem__))
        output = io.StringIO()
        with redirect_stdout(output):
            exec(compile(source(PROBE), PROBE, "exec"), {"dbutils": dbutils})
        self.assertEqual(output.getvalue().strip(), "E06_PROBE_OK " + stage)

    def test_failure_is_scoped_to_second_task(self):
        self.execute("start", "true")
        with self.assertRaisesRegex(RuntimeError, "E06_INTENTIONAL_FAILURE"):
            self.execute("controlled_failure", "true")
        self.execute("downstream_validation", "true")

    def test_repair_parameter(self):
        for stage in LAB_CHAIN:
            self.execute(stage, "false")

    def test_invalid_widget_values_fail_closed(self):
        for stage, flag in [("wrong", "false"), ("controlled_failure", ""), ("controlled_failure", "0")]:
            with self.assertRaises(ValueError):
                self.execute(stage, flag)


class SyntheticEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.sizes, self.ref = baseline()
        self.rows = [f"{key} SKIPPED {n} version 0 CREATE TABLE AS SELECT" for key, n in self.sizes[0].items()]
        self.bronze = (self.rows + ["E02_FINGERPRINT " + self.ref["E02"], "CREATED 0 SKIPPED 10"]) * 2
        self.bronze += ["IDEMPOTENCY_OK 10 SKIPPED | 0 cambios de versión"]

    def test_double_pass_and_correct_totals(self):
        verify_output(self.bronze, self.sizes[0], self.ref, 0)

    def test_duplicate_table_and_missing_pass(self):
        for invalid in ([self.rows[1]] + self.bronze[1:], self.bronze[12:], self.bronze[:-1]):
            with self.assertRaises(ValueError):
                verify_output(invalid, self.sizes[0], self.ref, 0)

    def test_changed_version_created_or_fingerprint(self):
        for before, after in [("version 0", "version 1"), ("SKIPPED", "CREATED"),
                              (self.ref["E02"], "0" * 64), ("CREATE TABLE AS SELECT", "WRITE")]:
            with self.assertRaises(ValueError):
                verify_output([s.replace(before, after) for s in self.bronze], self.sizes[0], self.ref, 0)

    def test_silver_quality_zero_is_a_successful_measurement(self):
        detail = (self.rows + ["E03_FINGERPRINT " + self.ref["E03"], "CREATED 0 SKIPPED 10"]) * 2
        logs = ["E02_FINGERPRINT " + self.ref["E02"], "ERROR invoices.row_loss 0"] + detail
        logs.append("SILVER_IDEMPOTENCY_OK 10 SKIPPED | 0 cambios de versión")
        verify_output(logs, self.sizes[1], self.ref, 1)
        with self.assertRaises(ValueError):
            verify_output(logs + ["ERROR invoices.row_loss 1"], self.sizes[1], self.ref, 1)

    def test_reconciliation_snapshot(self):
        detail = [f"{t} SKIPPED {n} version 0 CREATE TABLE AS SELECT" for t, n in self.sizes[2].items()]
        lines = ["E03_FINGERPRINT " + self.ref["E03"]]
        lines += (detail + ["E04_FINGERPRINT " + self.ref["E04"], "CREATED 0 SKIPPED 3 VALIDATED 0"]) * 2
        lines.append("E04_IDEMPOTENCY_OK 3 SKIPPED | 0 cambios de versión")
        verify_output(lines, self.sizes[2], self.ref, 2)
        with self.assertRaises(ValueError):
            verify_output(lines[:1] + lines[2:], self.sizes[2], self.ref, 2)

    def test_gold_guard_and_unchanged_objects(self):
        lines = ["SOURCE_OK catalog.silver 10 73434 " + self.ref["E03"],
                 "SOURCE_OK catalog.reconciliation 3 36395 " + self.ref["E04"]]
        detail = [f"{t} SKIPPED {n} version 0 CREATE TABLE AS SELECT" for t, n in self.sizes[3].items()]
        lines += (detail + ["E05_FINGERPRINT " + self.ref["E05"], "CREATED 0 SKIPPED 8 VALIDATED 0"]) * 2
        lines.append("E05_IDEMPOTENCY_OK 8 SKIPPED | 0 cambios de versión")
        verify_output(lines, self.sizes[3], self.ref, 3)
        with self.assertRaises(ValueError):
            verify_output([line.replace("36395", "36394") for line in lines], self.sizes[3], self.ref, 3)

    def test_independent_gold_requires_both_sources(self):
        lines = ["SOURCE_OK catalog.silver 10 73434 " + self.ref["E03"],
                 "SOURCE_OK catalog.reconciliation 3 36395 " + self.ref["E04"]]
        lines.extend(f"{name} VALIDATED {n} version 0 CREATE TABLE AS SELECT" for name, n in self.sizes[3].items())
        lines.extend(["E05_FINGERPRINT " + self.ref["E05"], "CREATED 0 SKIPPED 0 VALIDATED 8",
                      "E05_VALIDATION_OK 8 VALIDATED"])
        verify_output(lines, self.sizes[3], self.ref, 4)
        with self.assertRaises(ValueError):
            verify_output(lines[1:], self.sizes[3], self.ref, 4)


if __name__ == "__main__":
    unittest.main()
