# Databricks notebook source
# MAGIC %md
# MAGIC # E05 · Validaciones previas, publicación exclusiva y verificación
# MAGIC Solo definiciones. Sin lógica de escritura fuera de la lista de tablas Gold.

# COMMAND ----------

from collections import Counter
from datetime import date
from decimal import Decimal
from uuid import uuid4
from pyspark.sql import functions as F

GOLD = f"{CATALOG}.gold"
RECON_05_SCHEMA = f"{CATALOG}.reconciliation"
SOURCE_ROWS_05 = {"invoice_reconciliation": 33078, "claim_reconciliation": 650,
                  "commission_reconciliation": 2667}
EVIDENCE_05 = {"_silver_fingerprint": SILVER_05, "_reconciliation_fingerprint": RECON_05,
               "_ruleset": "E05-v1", "currency_status": "UNSPECIFIED"}


def gold_name(table):
    check(table in ROWS_05, "Tabla fuera del contrato Gold")
    return f"{GOLD}.{table}"


def guard_inputs():
    # Reutilizar la función de estado y la serialización de las huellas de E03/E04.
    for schema, sizes, approved in (
        (SILVER, {t: spec["rows"] for t, spec in FILES.items()}, SILVER_05),
        (RECON_05_SCHEMA, SOURCE_ROWS_05, RECON_05),
    ):
        states = {}
        for table, limit in sizes.items():
            name = f"{schema}.{table}"
            rows = spark.table(name).limit(limit + 1).count()
            states[table] = table_state(name, rows)
        check(all(item["version"] == 0 for item in states.values()), f"Versión de origen no aprobada: {schema}")
        actual = snapshot_hash(states)
        check(actual == approved, f"Snapshot distinto del aprobado: {schema}")
        print("SOURCE_OK", schema, len(states), sum(r["rows"] for r in states.values()), actual)


def same_rows(left, right, label):
    # Comparar ambas direcciones con multiplicidad, incluso ante importes cero o filas idénticas.
    delta = left.exceptAll(right).union(right.exceptAll(left))
    check(not delta.take(1), f"Contenido o multiplicidad diferentes: {label}")


def validate_shape(table, frame, columns):
    expected = ROWS_05[table]
    pk = "date_key" if table == "dim_date" else GRAINS[table][2]
    stats = frame.agg(F.count("*").alias("n"), F.countDistinct(pk).alias("unique_pk"),
                      *(F.count(col).alias("n_" + col) for col in columns)).first()
    check(all(n == expected for n in stats), f"Grano, nulos o volumen: {table}")
    print("GRAIN_OK", table, pk, stats["n"])
    if table == "dim_date":
        return
    origin, raw_id, key = GRAINS[table]
    namespace = RECON_05_SCHEMA if origin in RECON_PARENTS else SILVER
    same_rows(frame.select(key), spark.table(f"{namespace}.{origin}").select(raw_id), table + ".keys")


def validate_dimensions(frames, first, last):
    days = frames["dim_date"]
    day = F.col("calendar_date")
    bounds = days.agg(F.min(day), F.max(day), F.countDistinct(day)).first()
    check(tuple(bounds) == (first, last, (last - first).days + 1), "Calendario incompleto")
    check(not days.where(F.col("date_key") != F.expr(date_key("calendar_date"))).take(1),
          "Clave de fecha incompatible")
    keys = days.select("date_key")
    for table, roles in DATE_ROLES.items():
        values = frames[table].select(F.explode(F.array(*roles)).alias("date_key"))
        check(not values.join(keys, "date_key", "left_anti").take(1), f"Falta fecha: {table}")

        primary = GRAINS[table][2]
        for role, (origin, raw) in roles.items():
            source = spark.table(silver_name(origin))
            parent = "claim_id" if origin == "claim_assessments" else "id"
            same_rows(frames[table].select(primary, role),
                      source.select(parent, F.expr(date_key(raw))), f"{table}.{role}")

    plans = frames["dim_plan"].select("plan_key")
    policies = frames["dim_policy"].select("policy_key", "plan_key")
    check(not policies.join(plans, "plan_key", "left_anti").take(1), "Plan huérfano en dim_policy")
    pairs = None
    for table, frame in frames.items():
        if table.startswith("fact_"):
            part = frame.select("policy_key", "plan_key")
            pairs = part if pairs is None else pairs.unionByName(part)
    check(not pairs.join(policies, ["policy_key", "plan_key"], "left_anti").take(1),
          "Póliza o plan incompatible en los hechos")
    print("DIMENSION_KEYS_OK 10 roles | calendario", first, last)


APPROVED_TOTALS_05 = {
    "amount_due": "4212109.90",
    "amount_paid": "3871644.85",
    "estimated_loss": "1285688.50",
    "approved_amount": "549028.86",
    "deductible": "325000.00",
    "paid_amount": "339127.98",
    "commission_amount": "33950.11",
}


def validate_amounts(frames):
    # Contrastar importes y claves a nivel de fila y por total con Silver, no con otro hecho.
    for table, money in AMOUNTS_05.items():
        frame = frames[table]
        _, _, key = GRAINS[table]
        for field, (origin, raw) in money.items():
            source = spark.table(silver_name(origin))
            foreign = "claim_id" if origin == "claim_assessments" else "id"
            check(frame.schema[field].dataType.simpleString() == "decimal(18,2)", f"Precisión: {field}")
            same_rows(frame.select(key, field), source.select(foreign, raw), table + "." + field)
            expected = source.agg(F.sum(raw)).first()[0]
            total = frame.agg(F.sum(field)).first()[0]
            check(isinstance(total, Decimal) and total == expected == Decimal(APPROVED_TOTALS_05[field]),
                  f"Importe distinto: {table}.{field}")
            print("GOLD_CONSERVED", table, field, str(total))


def check_documents(frames):
    # El enlace verifica el multiconjunto completo de documentos, sin unir dos hechos para sumar.
    for header, payment, key in [
        ("fact_invoices", "fact_payments", "invoice_id"),
        ("fact_claims", "fact_claim_payments", "claim_id"),
    ]:
        parent = frames[header]
        events = frames[payment]
        observed = events.groupBy(key).count()
        expected = parent.where(F.col("payment_count") > 0).select(key, "payment_count")
        same_rows(expected, observed, f"Movimientos por {key}")
        check(not events.join(parent.select(key, "policy_key"), [key, "policy_key"], "left_anti").take(1),
              f"Documento sin póliza coherente: {payment}")
    commissions = frames["fact_commissions"].select("payment_id", "invoice_id", "policy_key")
    receipts = frames["fact_payments"].select("payment_id", "invoice_id", "policy_key")
    check(not commissions.join(receipts, commissions.columns, "left_anti").take(1),
          "Comisión sin cobro, factura y póliza coherentes")


def validate_indicators(frames):
    invoices = frames["fact_invoices"]
    claims = frames["fact_claims"]
    settlements = frames["fact_claim_payments"]
    fees = frames["fact_commissions"]
    check(not fees.where(F.col("agent_check") != "NOT_EVALUABLE").take(1), "Agente sin evidencia")
    counts = (
        invoices.where((F.col("collection_state") == "FULL") & (F.col("payment_count") > 0)).count(),
        invoices.where((F.col("collection_state") == "NO_PAYMENT") & (F.col("payment_count") == 0)).count(),
        claims.where(F.col("claim_status") == "approved").count(),
        claims.where(F.col("claim_status") == "denied").count(),
        claims.where(F.col("claim_status") == "under review").count(),
        claims.where((F.col("claim_status") == "approved") & (F.col("payment_count") == 0)).count(),
        claims.where(F.col("settlement_state") == "MATCHED").count(),
        settlements.where(F.col("paid_amount") == 0).count(),
        fees.where(F.col("commission_status") == "paid").count(),
        fees.where(F.col("commission_status") == "pending").count(),
    )
    check(counts == (30408, 2670, 463, 113, 74, 155, 308, 121, 2457, 210), "Indicadores distintos del cierre E04")
    print("GOLD_COUNTS", *counts)


def expected_gold():
    guard_inputs()
    bounds = spark.sql(bounds_sql(SILVER)).first()
    first, last = bounds["lo"], bounds["hi"]
    check(isinstance(first, date) and isinstance(last, date) and first <= last, "Extremos temporales inválidos")
    check((last - first).days + 1 == ROWS_05["dim_date"], "Rango ajeno al snapshot")
    sqls = gold_sql(SILVER, RECON_05_SCHEMA, first, last)
    check(set(sqls) == set(ROWS_05), "Contrato Gold incompleto")
    frames = {}
    for table, sql in sqls.items():
        frame = spark.sql(sql)
        validate_shape(table, frame, frame.columns)
        for column, value in EVIDENCE_05.items():
            frame = frame.withColumn(column, F.lit(value))
        frames[table] = frame
    validate_dimensions(frames, first, last)
    check_documents(frames)
    validate_amounts(frames)
    validate_indicators(frames)
    print("GOLD_PREFLIGHT_OK 3 DIM | 5 FACT | 67111 filas de hechos")
    return frames


# COMMAND ----------

def inspect_gold(table, expected):
    name = gold_name(table)
    if not spark.catalog.tableExists(name):
        return None
    state = table_state(name, ROWS_05[table])
    check(state["version"] == 0 and state["operation"] == "CREATE TABLE AS SELECT", f"Historial distinto: {name}")
    actual = spark.table(name)
    fields = lambda df: [(f.name, f.dataType) for f in df.schema.fields]
    check(fields(expected) == fields(actual), f"Esquema diferente: {name}")
    same_rows(expected, actual, name)
    check(state == table_state(name, actual.count()), f"Conteo o versión inestable: {name}")
    return state


def create_gold(table, frame):
    name = gold_name(table)
    view = f"gold_input_{uuid4().hex}"
    frame.createTempView(view)
    try:
        spark.sql(f"CREATE TABLE {name} USING DELTA AS SELECT * FROM {view}").collect()
    finally:
        spark.catalog.dropTempView(view)


def gold_pass(read_only=False):
    frames = expected_gold()
    # El primer CTAS solo se habilita cuando se resolvieron los ocho destinos.
    known = {}
    for table, frame in frames.items():
        state = inspect_gold(table, frame)
        if state is not None:
            known[table] = state
    missing = sorted(set(frames) - set(known))
    print("E05_PREFLIGHT", len(known), "verificadas | faltan", missing)
    check(not read_only or not missing, "Snapshot Gold incompleto")
    guard_inputs()
    states, actions = {}, Counter()
    for table, frame in frames.items():
        if table in known:
            state = known[table]
            action = "VALIDATED" if read_only else "SKIPPED"
        else:
            create_gold(table, frame)
            state = inspect_gold(table, frame)
            check(state is not None, f"Destino invisible: {table}")
            action = "CREATED"
        states[table] = state
        actions[action] += 1
        print(table, action, state["rows"], "version", state["version"], state["operation"])
    guard_inputs()
    check(set(states) == set(ROWS_05), "Faltan tablas Gold")
    print("E05_FINGERPRINT", snapshot_hash(states))
    print("CREATED", actions["CREATED"], "SKIPPED", actions["SKIPPED"], "VALIDATED", actions["VALIDATED"])
    return states, actions


def run_gold_twice():
    first, _ = gold_pass()
    second, actions = gold_pass()
    check(actions == {"SKIPPED": 8} and first == second, "Escrituras o cambios entre pasadas")
    print("E05_IDEMPOTENCY_OK 8 SKIPPED | 0 cambios de versión")
