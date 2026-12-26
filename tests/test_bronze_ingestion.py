"""Regresión del flujo de la celda 3 sin instalar Spark ni leer los CSV."""
import ast
import re
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import Mock, call

NOTEBOOKS = Path(__file__).resolve().parents[1] / "notebooks"


def load_ingestion():
    # Reutilizar el manifiesto literal del contrato sin importar PySpark.
    contract = (NOTEBOOKS / "00_bronze_contract.py").read_text(encoding="utf-8-sig")
    config = {}
    for node in ast.parse(contract).body:
        if isinstance(node, ast.Assign) and node.targets[0].id in {"FILES", "CATALOG"}:
            config[node.targets[0].id] = ast.literal_eval(node.value)
    source = (NOTEBOOKS / "01_bronze_ingestion.py").read_text(encoding="utf-8-sig")
    cell = source.split("# COMMAND ----------")[2]
    env = dict(config, Counter=Counter, F=Mock(), spark=Mock(), evidence=Mock(),
               file_path=Mock(), sources=Mock(), validate_table=Mock(), print=Mock())
    env["qualified"] = lambda table: f"{config['CATALOG']}.bronze.{table}"
    exec(compile(cell, "01_bronze_ingestion.py:celda_3", "exec"), env)
    return env


class BronzeCreationTests(unittest.TestCase):
    def setUp(self):
        self.env = load_ingestion()
        self.ingest = self.env["ingest_once"]
        self.spark = self.env["spark"]
        self.validate = self.env["validate_table"]
        self.frames = {name: Mock(spec=["withColumn", "createTempView"])
                       for name in self.env["FILES"]}
        for frame in self.frames.values():
            frame.withColumn.return_value = frame
        self.env["sources"].return_value = self.frames
        self.targets = {}
        self.spark.catalog.tableExists.side_effect = self.targets.__contains__
        self.validate.side_effect = lambda table, frame: self.targets[self.env["qualified"](table)]

    def test_create_then_skip_without_writing(self):
        def create(sql):
            match = re.fullmatch(r"CREATE TABLE ([\w.]+) USING DELTA AS SELECT \* FROM (\w+)", sql)
            self.assertIsNotNone(match, sql)
            name, view = match.groups()
            table = name.split(".")[-1]
            self.assertEqual(name, self.env["qualified"](table))
            self.assertNotIn(name, self.targets)
            self.frames[table].createTempView.assert_called_once_with(view)
            self.targets[name] = dict(rows=self.env["FILES"][table]["rows"], version=0, operation="CTAS")
            return Mock()

        self.spark.sql.side_effect = create
        first, actions = self.ingest()
        self.assertEqual(actions, {"CREATED": 10})
        views = [frame.createTempView.call_args.args[0] for frame in self.frames.values()]
        self.assertEqual(len(set(views)), 10)
        self.assertEqual(self.spark.catalog.dropTempView.call_args_list, [call(v) for v in views])
        for frame in self.frames.values():
            self.assertEqual([c.args[0] for c in frame.withColumn.call_args_list],
                             ["_source_file", "_source_sha256", "_ingested_at"])
        second, actions = self.ingest()
        self.assertEqual(actions, {"SKIPPED": 10})
        self.assertEqual(first, second)
        self.assertEqual(self.spark.sql.call_count, 10)
        self.assertEqual(self.validate.call_count, 20)
        self.assertEqual(self.spark.catalog.dropTempView.call_count, 10)

    def test_concurrent_creation_propagates_and_releases_view(self):
        self.spark.sql.side_effect = RuntimeError("TABLE_OR_VIEW_ALREADY_EXISTS")
        with self.assertRaisesRegex(RuntimeError, "TABLE_OR_VIEW_ALREADY_EXISTS"):
            self.ingest()
        self.assertEqual(self.spark.sql.call_count, 1)
        frame = next(iter(self.frames.values()))
        view = frame.createTempView.call_args.args[0]
        self.spark.catalog.dropTempView.assert_called_once_with(view)
        self.validate.assert_not_called()
        self.env["evidence"].assert_not_called()

    def test_view_collision_does_not_remove_another_view(self):
        frame = next(iter(self.frames.values()))
        frame.createTempView.side_effect = RuntimeError("TEMP_VIEW_ALREADY_EXISTS")
        with self.assertRaisesRegex(RuntimeError, "TEMP_VIEW_ALREADY_EXISTS"):
            self.ingest()
        self.spark.sql.assert_not_called()
        self.spark.catalog.dropTempView.assert_not_called()

    def test_last_table_conflict_blocks_all_creations(self):
        last = next(reversed(self.frames))
        self.targets[self.env["qualified"](last)] = {}
        self.validate.side_effect = ValueError("Conflicto de esquema")
        with self.assertRaisesRegex(ValueError, "Conflicto de esquema"):
            self.ingest()
        self.spark.sql.assert_not_called()
        for frame in self.frames.values():
            frame.createTempView.assert_not_called()


if __name__ == "__main__":
    unittest.main()
