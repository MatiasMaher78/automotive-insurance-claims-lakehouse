# Databricks notebook source
# MAGIC %md
# MAGIC # Contrato del snapshot Auto v2 100K
# MAGIC Compartido por 01 y 02. Solo define funciones y constantes.

# COMMAND ----------

import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

from pyspark.sql import functions as F
from pyspark.sql.types import StringType, StructField, StructType, TimestampType

CATALOG = "automotive_insurance"
BRONZE = f"{CATALOG}.bronze"
LANDING = f"/Volumes/{CATALOG}/landing/insurance_source/insurance_v2_100k_auto"
# Contrato incorporado para importar los notebooks sin subir el informe local.
REPORT_SHA256 = "c69d636ed6cc99d964659376c4f63f1031ce46c457bae4e7bb90299c88e3dbd1"
FILES = {
    "policy_categories": {
        "columns": [
            "id",
            "name"
        ],
        "rows": 1,
        "bytes": 15,
        "sha256": "7d4d8495ded7ea1c95bd907ccc628bdbaf27d4e1a8e8262c76ad036975c3a500"
    },
    "policy_plans": {
        "columns": [
            "id",
            "category_id",
            "name",
            "max_coverage",
            "min_premium"
        ],
        "rows": 5,
        "bytes": 173,
        "sha256": "289ba1fa1b4e1f0a0892b4ff6d7023bad50308be20eb1202a702a9e0182ddca1"
    },
    "policies": {
        "columns": [
            "id",
            "plan_id",
            "coverage",
            "premium",
            "start_date",
            "end_date",
            "status"
        ],
        "rows": 2667,
        "bytes": 126489,
        "sha256": "a38118d3d241d7e1d93b9d7bf2c73276775b5f74cc18dd7ab5db038031ff5986"
    },
    "vehicles": {
        "columns": [
            "id",
            "policy_id",
            "make",
            "model",
            "year",
            "value"
        ],
        "rows": 3000,
        "bytes": 109762,
        "sha256": "7061b3bb7e61f22763a1a2de5b9ad229c5ec6750be4ebe3f8ec60f0c21981f0e"
    },
    "invoices": {
        "columns": [
            "id",
            "policy_id",
            "amount_due",
            "issue_date",
            "due_date",
            "status"
        ],
        "rows": 33078,
        "bytes": 1497985,
        "sha256": "0e8213d8017dc13c108d876ccf4e7e2aab2bcfb50c418b9ecd6828335f1415c5"
    },
    "payments": {
        "columns": [
            "id",
            "invoice_id",
            "amount_paid",
            "date",
            "method"
        ],
        "rows": 30408,
        "bytes": 1152120,
        "sha256": "c0ef899344cd8df0e4c095bd73b7fec57141631d6866dce5a6bd6750a07e584b"
    },
    "commissions": {
        "columns": [
            "id",
            "policy_id",
            "payment_id",
            "amount",
            "date",
            "rate",
            "status"
        ],
        "rows": 2667,
        "bytes": 106102,
        "sha256": "5d3d2ceaf7e87ab723df54b30ec4452c2098ff282d7ff57be5aef8adb54e5149"
    },
    "claims": {
        "columns": [
            "id",
            "policy_id",
            "estimated_loss",
            "incident_date",
            "report_date",
            "status"
        ],
        "rows": 650,
        "bytes": 29339,
        "sha256": "4dcf36e7bef23e947e5a5671abe0e8659f386fae79808c495ae1bf011744d58a"
    },
    "claim_assessments": {
        "columns": [
            "id",
            "claim_id",
            "approved",
            "date",
            "deductible",
            "status"
        ],
        "rows": 650,
        "bytes": 23560,
        "sha256": "3d4e33e451fff9a93330611ae19b7e3c23e0a6a89b17cf8826d31039bc6b932b"
    },
    "claim_payments": {
        "columns": [
            "id",
            "claim_id",
            "amount",
            "date",
            "method"
        ],
        "rows": 308,
        "bytes": 11154,
        "sha256": "74702d4a4142997e06b53a3ea29efaa45ec81dfe5465855bc72107b0a703dfe1"
    }
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def file_path(table):
    return f"{LANDING}/{table}.csv"


def check_directory():
    volume = spark.sql(f"""
        SELECT volume_type FROM {CATALOG}.information_schema.volumes
        WHERE volume_catalog = '{CATALOG}' AND volume_schema = 'landing'
          AND volume_name = 'insurance_source'
    """).collect()
    require(len(volume) == 1 and volume[0][0] == "MANAGED", "Volumen administrado requerido")
    expected = {t + ".csv" for t in FILES}
    entries = list(Path(LANDING).iterdir())
    names = {entry.name for entry in entries}
    require(names == expected and len(entries) == 10,
            f"Faltantes: {sorted(expected - names)}. Entradas extra: {len(names - expected)}")
    for entry in entries:
        require(entry.is_file() and not entry.is_symlink(), f"Archivo inválido: {entry.name}")


def read_verified(table, spec):
    path = Path(file_path(table))
    require(path.stat().st_size == spec["bytes"], f"Tamaño: {table}")
    content = path.read_bytes()
    require(len(content) == spec["bytes"] and hashlib.sha256(content).hexdigest() == spec["sha256"],
            f"SHA-256: {table}")
    records = csv.reader(io.StringIO(content.decode("utf-8"), newline=""), strict=True)
    columns = spec["columns"]
    require(next(records, None) == columns, f"Cabecera: {table}")
    expected = Counter()
    ids = set()
    for row in records:
        require(len(row) == len(columns) and all(v.strip() for v in row), f"Registro: {table}")
        require(row[0] not in ids, f"PK duplicada: {table}")
        ids.add(row[0])
        expected[tuple(row)] += 1
    require(len(ids) == spec["rows"], f"Conteo: {table}")

    schema = StructType([StructField(c, StringType(), True) for c in columns])
    frame = (spark.read.schema(schema)
             .options(header="true", enforceSchema="false", mode="FAILFAST", encoding="UTF-8",
                      sep=",", quote='"', escape='"', multiLine="false",
                      unescapedQuoteHandling="RAISE_ERROR", maxColumns=str(len(columns)),
                      ignoreLeadingWhiteSpace="false", ignoreTrailingWhiteSpace="false")
             .csv(str(path)))
    # El mayor CSV mide menos de 1,5 MB. Materializar evita releer un archivo
    # distinto entre la comprobación de bytes y la escritura diferida de Spark.
    rows = [tuple(row) for row in frame.collect()]
    require(Counter(rows) == expected, f"Lectura Spark distinta de los bytes aprobados: {table}")
    return spark.createDataFrame(rows, schema)


def sources():
    check_directory()
    frames = {}
    for table, spec in FILES.items():
        frames[table] = read_verified(table, spec)
        print("FILE_OK", table + ".csv", spec["bytes"], spec["sha256"], spec["rows"])
    check_directory()
    print("FILES_OK", len(frames), "COLUMNAS", sum(len(s["columns"]) for s in FILES.values()))
    return frames


def qualified(table):
    return f"{BRONZE}.{table}"


def latest(name):
    return spark.sql(f"DESCRIBE HISTORY {name} LIMIT 1").select("version", "operation").first()


def validate_table(table, source):
    name = qualified(table)
    spec = FILES[table]
    kind = spark.sql(f"DESCRIBE TABLE EXTENDED {name}").collect()
    properties = {r[0].strip(): r[1] for r in kind if r[0]}
    require(properties.get("Type") == "MANAGED" and properties.get("Provider", "").lower() == "delta",
            f"Conflicto de tipo o proveedor: {name}")
    detail = spark.sql(f"DESCRIBE DETAIL {name}").select("format", "id").first()
    require(detail["format"] == "delta" and detail["id"], f"Detalle Delta: {name}")
    before = latest(name)
    require(before is not None, f"Historial vacío: {name}")

    target = spark.table(name)
    schema = source.schema.fields + [
        StructField("_source_file", StringType(), True),
        StructField("_source_sha256", StringType(), True),
        StructField("_ingested_at", TimestampType(), True),
    ]
    require(target.schema == StructType(schema), f"Conflicto de esquema: {name}")
    stats = spark.sql(f"""
        SELECT count(*) AS n, count(DISTINCT id) AS keys_found,
               count(DISTINCT _ingested_at) AS batches,
               count_if(_ingested_at IS NULL OR _ingested_at > current_timestamp()
                        OR NOT (_source_file <=> '{file_path(table)}')
                        OR NOT (_source_sha256 <=> '{spec["sha256"]}')) AS invalid_meta
        FROM {name}
    """).first()
    require(stats.n == stats.keys_found == spec["rows"], f"Conteo o PK: {name}")
    require(stats.invalid_meta == 0 and stats.batches == 1, f"Procedencia: {name}")
    business = target.select(*spec["columns"])
    missing = source.exceptAll(business)
    extra = business.exceptAll(source)
    require(not missing.unionByName(extra).take(1), f"Diferencia CSV/Delta: {name}")
    after = latest(name)
    require(before == after, f"Versión modificada durante la validación: {name}")
    return dict(rows=stats.n, version=after.version, operation=after.operation,
                identity=detail["id"])


def evidence(results):
    require(set(results) == set(FILES) and sum(r["rows"] for r in results.values()) == 73434,
            "Instantánea incompleta")
    # La huella permite comparar las identidades y versiones sin divulgar IDs.
    payload = json.dumps(results, sort_keys=True).encode()
    print("SNAPSHOT_OK 10 MANAGED DELTA | 73434 filas | 0 diferencias | 0 PK duplicadas")
    print("E02_FINGERPRINT", hashlib.sha256(payload).hexdigest())
