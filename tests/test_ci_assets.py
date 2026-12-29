"""E07 · Verificación estática de los activos Databricks. No ejecutar las celdas."""
from graphlib import TopologicalSorter
import json
import re

import pytest
import sqlglot
from sqlglot import exp
from sqlglot.errors import ErrorLevel

from jobs.check_evidence import MAIN, ROOT
from tools.check_repository import BRONZE_REPORT, allowed_path, findings

NOTEBOOKS = ROOT / "notebooks"
SOURCES = sorted(NOTEBOOKS.glob("*.py"))
QUERIES = sorted(NOTEBOOKS.glob("*.sql"))
LAB = MAIN.with_name("automotive_insurance_recovery_lab.json")
RUN = re.compile(r"# MAGIC %run \./([A-Za-z0-9_]+)")


def python_cells(source, label):
    """Compilar por celda para que una celda no pueda cerrar la sintaxis de otra."""
    if not source.startswith("# Databricks notebook source\n"):
        raise ValueError("Falta cabecera de notebook Python")
    dependencies = []
    for number, cell in enumerate(source.split("# COMMAND ----------"), start=1):
        lines = [line for line in cell.splitlines() if line.strip() and line != "# Databricks notebook source"]
        magic = [line for line in lines if line.startswith("# MAGIC")]
        if magic:
            if len(lines) != len(magic):
                raise ValueError(f"Celda mixta {number}")
            if magic[0] == "# MAGIC %md":
                continue
            run = RUN.fullmatch(magic[0])
            if len(magic) != 1 or not run:
                raise ValueError(f"Comando de notebook inválido en celda {number}")
            dependencies.append(run[1])
        else:
            compile(cell, f"{label}#cell{number}", "exec", dont_inherit=True)
    return dependencies


def sql_cell(cell):
    # SQLGlot trata CATALOG y VOLUME como comandos opacos. Aceptar solo
    # el DDL idempotente de Unity Catalog usado por el setup de Bronze.
    sql = re.sub(r"(?m)^\s*--[^\n]*", "", cell).strip()
    for kind, levels in (("CATALOG", 1), ("VOLUME", 3)):
        name = r"[A-Za-z_]\w*" + r"(?:\.[A-Za-z_]\w*)" * (levels - 1)
        if re.fullmatch(rf"CREATE\s+{kind}\s+IF\s+NOT\s+EXISTS\s+{name}\s*;", sql, re.I):
            return kind
    expressions = sqlglot.parse(sql, read="databricks", error_level=ErrorLevel.RAISE)
    if len(expressions) != 1:
        raise ValueError("Se requiere una sentencia por celda SQL")
    tree = expressions[0]
    if isinstance(tree, exp.Select):
        return "SELECT"
    if isinstance(tree, exp.Create) and tree.args["kind"] == "SCHEMA" and tree.args.get("exists"):
        return "SCHEMA"
    raise ValueError("Celda SQL vacía, destructiva o fuera del contrato")


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: p.name)
def test_python_notebook_cells(path):
    python_cells(path.read_text(encoding="utf-8-sig"), path.name)


@pytest.mark.parametrize("path", QUERIES, ids=lambda p: p.name)
def test_sql_notebook_cells(path):
    body = path.read_text(encoding="utf-8-sig")
    assert body.startswith("-- Databricks notebook source\n")
    kinds = [sql_cell(cell) for cell in body.split("-- COMMAND ----------")]
    if path.stem.startswith("12_"):
        assert kinds == ["SELECT"] * 7
    elif path.stem.startswith("00_"):
        assert kinds == ["CATALOG", "SCHEMA", "VOLUME", "SELECT", "SCHEMA", "SELECT"]
    else:
        assert kinds == ["SCHEMA"]


def test_notebook_inventory_and_run_targets():
    assert len(SOURCES) >= 16 and len(QUERIES) >= 5
    graph = {p.stem: python_cells(p.read_text(encoding="utf-8-sig"), p.name) for p in SOURCES}
    for stem, targets in graph.items():
        assert set(targets) <= graph.keys(), stem
    assert set(TopologicalSorter(graph).static_order()) == graph.keys()


def test_invalid_python_cannot_span_two_cells():
    with pytest.raises(SyntaxError):
        python_cells("# Databricks notebook source\nx = (\n# COMMAND ----------\n1)\n", "sample")


def test_invalid_magic_is_rejected():
    with pytest.raises(ValueError):
        python_cells("# Databricks notebook source\n# MAGIC %run ../private", "sample")


@pytest.mark.parametrize("sql", ["SELECT a FROM", "SELECT 1; SELECT 2;", "DROP TABLE sandbox.t",
                                "CREATE VOLUME IF NOT EXISTS c.missing;", "CREATE CATALOG unsafe;"])
def test_invalid_sql_is_rejected(sql):
    with pytest.raises((ValueError, sqlglot.errors.SqlglotError)):
        sql_cell(sql)


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Clave duplicada en la configuración")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("Constante JSON inválida")


def parse_job(text):
    return json.loads(text, object_pairs_hook=unique_fields, parse_constant=reject_constant)


def test_two_strict_job_definitions():
    # El resto de la semántica del DAG ya se controla en test_orchestration.py.
    assert set(MAIN.parent.glob("*.json")) == {MAIN, LAB}
    for p in (MAIN, LAB):
        job = parse_job(p.read_text(encoding="utf-8"))
        assert job["name"] == p.stem
        assert type(job["max_concurrent_runs"]) is int
        assert type(job["timeout_seconds"]) is int
        for task in job["tasks"]:
            assert type(task["max_retries"]) is int
            assert type(task["timeout_seconds"]) is int
            target = task["notebook_task"]["notebook_path"].split("/")[-1]
            assert (NOTEBOOKS / (target + ".py")).is_file()


@pytest.mark.parametrize("invalid", ['{"tasks": [}', '{"k": {"a": 1, "a": 2}}', '{"n": NaN}'])
def test_invalid_job_json(invalid):
    with pytest.raises(ValueError):
        parse_job(invalid)


def test_public_paths_only():
    for path in ("LICENSE", BRONZE_REPORT, MAIN.relative_to(ROOT).as_posix(), LAB.relative_to(ROOT).as_posix()):
        assert allowed_path(path)
    for path in ("docs/LICENSE", "data/LICENSE", "LICENSE.txt", "LICENSE.bak", "license",
                 "data/rows.py", "reports/e06/principal/private.txt", "tmp/dump.parquet",
                 ".env.local", "certificate.pem", "jobs/another.json", "notes.csv", "evidence/run.md",
                 "backup.zip", ".ssh/id_rsa", ".databrickscfg", "secrets.md", "data/rows.csv.py"):
        assert not allowed_path(path)


def test_confidential_content_in_public_document():
    examples = [
        "da" + "pi" + "a" * 32,
        "git" + "hub_pat_" + "t" * 40,
        "-----BEGIN " + "PRIVATE KEY-----",
        "client_" + "secret=" + "x" * 32,
        "someone" + "@" + "example.invalid",
        "/Workspace/" + "Users/" + "example/notebook",
        "https://workspace" + ".cloud.databricks.com/jobs",
        "run_" + "id = " + "9" * 10,
        "example " + "SKIPPED 5 version 0 CREATE TABLE AS SELECT",
    ]
    for value in examples:
        assert list(findings(value))
    assert not list(findings("https://docs.databricks.com/aws/en/jobs/monitor"))
    assert not list(findings("https://www.databricks.com/"))
    assert list(findings("https://docs." + "cloud.databricks.com/jobs"))
    assert not list(findings("E05_FINGERPRINT = " + "b" * 64))
