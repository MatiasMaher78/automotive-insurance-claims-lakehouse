# Databricks notebook source
# MAGIC %md
# MAGIC # Silver · contrato de la instantánea aprobada
# MAGIC Solo definiciones. Tipos Spark del manifiesto E01 y vocabularios de prepare_auto.py.

# COMMAND ----------

import hashlib
import json
from collections import Counter
from uuid import uuid4

APPROVED_BRONZE = "0585838822ce5f8237aa742cfc725db895b02dc5f338636bcb84fb3b84174b22"
SILVER = f"{CATALOG}.silver"
SCHEMAS = {'policy_categories': {'id': 'BIGINT', 'name': 'STRING'},
 'policy_plans': {'id': 'BIGINT',
                  'category_id': 'BIGINT',
                  'name': 'STRING',
                  'max_coverage': 'DECIMAL(18,2)',
                  'min_premium': 'DECIMAL(18,2)'},
 'policies': {'id': 'BIGINT',
              'plan_id': 'BIGINT',
              'coverage': 'DECIMAL(18,2)',
              'premium': 'DECIMAL(18,2)',
              'start_date': 'DATE',
              'end_date': 'DATE',
              'status': 'STRING'},
 'vehicles': {'id': 'BIGINT',
              'policy_id': 'BIGINT',
              'make': 'STRING',
              'model': 'STRING',
              'year': 'INT',
              'value': 'DECIMAL(18,2)'},
 'invoices': {'id': 'BIGINT',
              'policy_id': 'BIGINT',
              'amount_due': 'DECIMAL(18,2)',
              'issue_date': 'DATE',
              'due_date': 'DATE',
              'status': 'STRING'},
 'payments': {'id': 'BIGINT',
              'invoice_id': 'BIGINT',
              'amount_paid': 'DECIMAL(18,2)',
              'date': 'DATE',
              'method': 'STRING'},
 'commissions': {'id': 'BIGINT',
                 'policy_id': 'BIGINT',
                 'payment_id': 'BIGINT',
                 'amount': 'DECIMAL(18,2)',
                 'date': 'DATE',
                 'rate': 'INT',
                 'status': 'STRING'},
 'claims': {'id': 'BIGINT',
            'policy_id': 'BIGINT',
            'estimated_loss': 'DECIMAL(18,2)',
            'incident_date': 'DATE',
            'report_date': 'DATE',
            'status': 'STRING'},
 'claim_assessments': {'id': 'BIGINT',
                       'claim_id': 'BIGINT',
                       'approved': 'DECIMAL(18,2)',
                       'date': 'DATE',
                       'deductible': 'DECIMAL(18,2)',
                       'status': 'STRING'},
 'claim_payments': {'id': 'BIGINT',
                    'claim_id': 'BIGINT',
                    'amount': 'DECIMAL(18,2)',
                    'date': 'DATE',
                    'method': 'STRING'}}

REFERENCES = {'policy_categories': {},
 'policy_plans': {'category_id': 'policy_categories.id'},
 'policies': {'plan_id': 'policy_plans.id'},
 'vehicles': {'policy_id': 'policies.id'},
 'invoices': {'policy_id': 'policies.id'},
 'payments': {'invoice_id': 'invoices.id'},
 'commissions': {'policy_id': 'policies.id', 'payment_id': 'payments.id'},
 'claims': {'policy_id': 'policies.id'},
 'claim_assessments': {'claim_id': 'claims.id'},
 'claim_payments': {'claim_id': 'claims.id'}}

DOMAINS = {'policy_categories.name': ['Auto'],
 'policy_plans.name': ['Auto Basic', 'Auto Plus', 'Auto Premier', 'Auto Standard', 'Motorcycle'],
 'vehicles.make': ['BMW',
                   'Chevrolet',
                   'Ford',
                   'Honda',
                   'Hyundai',
                   'Jeep',
                   'Kia',
                   'Mazda',
                   'Nissan',
                   'Subaru',
                   'Tesla',
                   'Toyota'],
 'vehicles.model': ['Coupe', 'Hatchback', 'Minivan', 'Pickup', 'SUV', 'Sedan'],
 'policies.status': ['issued'],
 'invoices.status': ['issued'],
 'payments.method': ['bank transfer', 'card', 'check', 'direct debit'],
 'commissions.status': ['paid', 'pending'],
 'claims.status': ['approved', 'denied', 'under review'],
 'claim_assessments.status': ['approved', 'denied', 'pending'],
 'claim_payments.method': ['bank transfer', 'check']}

# SHA-256 del multiconjunto de columnas originales, independiente del orden de las filas.
ROW_DIGESTS = {'policy_categories': '801700958aefbb7885ba3a1fe0849255d5279b54beb4df16a85e64a0d1ced0ac',
 'policy_plans': '9cf6ed31deb22bd5b348f1163235019d47d6eee5a78f8a75708dc9a759aa2fca',
 'policies': '5814610a65e8cfd6283c34075f4eb9a63ad99da0c69e2669cdbfe41318ee3b91',
 'vehicles': 'bdbf8cd7216e2f7599c065b62b945c8ba1082ed3fc4cf6c8aa747dfb7f3ff97b',
 'invoices': 'af301146b19f500a5eb0d0307381432c23c85e9e4a50c1b677890005a9e241f5',
 'payments': '3debf62c18dc75a92c48b87274407e5093be0c72f7ac3c3c80dfc2eeea57ffee',
 'commissions': 'a2490a530e790ec71eed5b61df449adaa37a396eca33ab7d59f68a7ea9d1a069',
 'claims': 'cc35d7a0264aee7dff9a2a1ec099df48b0b18e90b801f4b9ea89a679f1031591',
 'claim_assessments': '71a0e0663ab4aa7a567ac77fa85a8ff6d20a96d489c9f4d990f7cc6f0df23908',
 'claim_payments': '57474ab99e6b3480fc1606888d40d492c582d1e845ef71a1c4559bbf5c3bbd88'}

BASELINES = {'policies_without_vehicle': 863,
 'policies_with_multiple_vehicles': 825,
 'approved_without_payment': 155}

PROVENANCE = {"_source_file": "STRING", "_source_sha256": "STRING", "_ingested_at": "TIMESTAMP"}
FORMATS = {
    "BIGINT": r"(?:0|[1-9][0-9]*)",
    "INT": r"(?:0|[1-9][0-9]*)",
    "DATE": r"[0-9]{4}-[0-9]{2}-[0-9]{2}",
    "DECIMAL(18,2)": r"-?[0-9]{1,16}(?:\.[0-9]{1,2})?",
}


def rows_digest(rows):
    payload = json.dumps(sorted(tuple(r) for r in rows), separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def snapshot_hash(results):
    # Misma serialización de evidence() de E02, sin imprimir identidades de Delta.
    return hashlib.sha256(json.dumps(results, sort_keys=True).encode()).hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(f"ERROR {message}")


def check_snapshot(results):
    check(set(results) == set(SCHEMAS) and snapshot_hash(results) == APPROVED_BRONZE,
          "Identidad, versión, operación o filas de Bronze distintas de E02")


def check_contract():
    check(set(SCHEMAS) == set(FILES) == set(ROW_DIGESTS) == set(REFERENCES), "Tablas del contrato")
    check(len(SCHEMAS) == 10 and sum(map(len, SCHEMAS.values())) == 55, "Columnas de origen")
    check(sum(spec["rows"] for spec in FILES.values()) == 73434, "Volumen del contrato")
    check(sum(map(len, REFERENCES.values())) == 10, "Cantidad de FK")
    for table, refs in REFERENCES.items():
        check(SCHEMAS[table].get("id") == "BIGINT", f"PK de {table}")
        for col, dest in refs.items():
            parent, key = dest.split(".")
            check(key == "id" and SCHEMAS[table].get(col) == SCHEMAS[parent][key],
                  f"FK incompatible: {table}.{col}")
    for table, spec in FILES.items():
        check(list(SCHEMAS[table]) == spec["columns"], f"Columnas de {table}")
        for col, kind in SCHEMAS[table].items():
            check(kind in FORMATS or (kind == "STRING" and f"{table}.{col}" in DOMAINS),
                  f"Tipo o dominio ausente: {table}.{col}")


class Quality:
    """Emite solo conteos. Acumula errores hasta el límite global de escritura."""

    def __init__(self):
        self.errors = []

    def metric(self, level, control, count):
        check(level in {"INFO", "WARNING", "ERROR"}, "Severidad desconocida")
        print(level, control, count)
        if level == "ERROR" and count:
            self.errors.append(control)

    def finding(self, control, count):
        expected = BASELINES[control]
        self.metric("WARNING" if count != expected else "INFO", control, count)
        print("BASELINE", control, expected)

    def gate(self):
        check(not self.errors, "Controles fallidos: " + ", ".join(self.errors))


def silver_name(table):
    return f"{SILVER}.{table}"


def plan_snapshot(frames, inspect, read_only=False):
    # Resolver todos los conflictos, incluso en la última tabla, antes del DDL.
    existing = {}
    for table, frame in frames.items():
        state = inspect(table, frame)
        if state is not None:
            existing[table] = state
    missing = [t for t in frames if t not in existing]
    print("SILVER_PREFLIGHT", len(existing), "verificadas | faltan", missing)
    check(not read_only or not missing, "Snapshot Silver incompleto")
    return existing


def create_exclusive(table, frame):
    # Mismo patrón de vista de sesión y CTAS exclusivo validado por Bronze.
    view = f"silver_input_{uuid4().hex}"
    frame.createTempView(view)
    try:
        spark.sql(f"CREATE TABLE {silver_name(table)} USING DELTA AS SELECT * FROM {view}").collect()
    finally:
        spark.catalog.dropTempView(view)
