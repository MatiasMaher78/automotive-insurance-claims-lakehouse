# Databricks notebook source
# MAGIC %md
# MAGIC # E04 · Control y publicación de las tres conciliaciones
# MAGIC Requiere las definiciones de 00 y 03, y las consultas de 06. Solo definiciones.

# COMMAND ----------

from collections import Counter
from uuid import uuid4
from pyspark.sql import functions as F

RECON = f"{CATALOG}.reconciliation"
APPROVED_SILVER = "091a01771d3820116a31b75086b0535b173aa88cdeac75a6a5a53f695f1b7bf1"
RULESET = "E04-v1"


def destination(table):
    check(table in OUTPUTS, "Destino fuera de conciliación")
    return f"{RECON}.{table}"


def silver_guard():
    states = {}
    for table, spec in FILES.items():
        name = silver_name(table)
        n = spark.table(name).limit(spec["rows"] + 1).count()
        states[table] = table_state(name, n)
    check(snapshot_hash(states) == APPROVED_SILVER, "Cambió el snapshot aprobado de Silver")
    print("E03_FINGERPRINT", APPROVED_SILVER)


def verify_sources():
    check_contract()
    silver_guard()
    frames = {}
    for table, fields in SCHEMAS.items():
        frame = spark.table(silver_name(table))
        check_schema(frame, {**fields, **PROVENANCE}, table)
        n = FILES[table]["rows"]
        stats = frame.agg(F.countDistinct("id"), F.count("*"),
                          *(F.count(col) for col in fields)).first()
        check(all(count == n for count in stats), f"Conteo, PK o nulos de Silver: {table}")
        frames[table] = frame
    # Solo las diez Silver aprobadas actúan como origen. Verificar el antecedente E02 incorporado.
    check(APPROVED_BRONZE == "0585838822ce5f8237aa742cfc725db895b02dc5f338636bcb84fb3b84174b22", "Contrato de linaje Bronze incompatible")
    dq = Quality()
    check_relations(frames, dq)
    dq.gate()
    # E01 y E03 confirman una evaluación por siniestro. Nunca elegir una arbitrariamente.
    evaluations = frames["claim_assessments"].select("claim_id")
    check(evaluations.distinct().count() == FILES["claims"]["rows"], "Evaluaciones ambiguas")
    for child, key in (("payments", "invoice_id"), ("claim_assessments", "claim_id"),
                       ("claim_payments", "claim_id"), ("commissions", "payment_id")):
        groups = (frames[child].groupBy(key).agg(F.count("*").alias("events_per_key"))
                  .groupBy("events_per_key").agg(F.count("*").alias("linked_keys")))
        print("CARDINALITY", child, sorted((r[0], r[1]) for r in groups.collect()))
    return frames


def check_grain(table, frame, source):
    key = OUTPUTS[table][0]
    ids = frame.select(F.col(key).alias("id"))
    expected = source.select("id")
    check(not expected.exceptAll(ids).unionByName(ids.exceptAll(expected)).take(1),
          f"Pérdida o multiplicación de claves: {table}")


def check_conservation(table, frame, sources):
    _, parent, _, money = OUTPUTS[table]
    check_grain(table, frame, sources[parent])
    schema = {f.name: f.dataType.simpleString() for f in frame.schema.fields}
    for column, kind in schema.items():
        check(kind not in {"float", "double"}, f"Tipo inexacto: {table}.{column}")
    for column in money:
        expected_type = "decimal(28,2)" if column in ("collected_amount", "paid_amount") else "decimal(18,2)"
        check(schema[column] == expected_type, f"Escala o precisión incompatible: {table}.{column}")
    for column in schema:
        if column.endswith("_difference"):
            check(schema[column] == "decimal(29,2)", f"Diferencia fuera de contrato: {table}.{column}")
    if parent == "commissions":
        check(schema["unrounded_amount"] == "decimal(33,6)" and schema["expected_amount"] == "decimal(28,2)",
              "Precisión de comisión inesperada")

    # Comparar sumas exactas a grano nativo. Nunca sumar la base repetible de una comisión.
    totals = frame.agg(*(F.sum(col).alias(col) for col in money)).first()
    for field, (origin, amount) in money.items():
        original = sources[origin].agg(F.sum(amount)).first()[0]
        check(original is not None and totals[field] == original,
              f"Descuadre técnico de {origin}.{amount} en {table}")
        print("CONSERVED", table, field, str(original))

    if parent in ("claims", "invoices"):
        child = "claim_payments" if parent == "claims" else "payments"
        check(frame.agg(F.sum("payment_count")).first()[0] == FILES[child]["rows"],
              f"Movimientos perdidos o duplicados en {table}")
    if parent == "commissions":
        check(not frame.where(F.col("expected_amount").isNull() & (F.col("link_state") == "MATCHED")).take(1),
              "Error de precisión en comisión evaluable")


def show_findings(outputs):
    invoice, claim, commission = (outputs[name] for name in
                                 ("invoice_reconciliation", "claim_reconciliation", "commission_reconciliation"))
    for frame, columns in [(invoice, ["collection_state"]), (claim, ["claim_status", "settlement_state"]),
                           (commission, ["commission_status", "link_state", "amount_state"])]:
        for row in frame.groupBy(*columns).count().orderBy(*columns).collect():
            print("BUSINESS", *row)
    approved = claim.where(F.col("claim_status") == "approved")
    absent = approved.where(F.col("payment_count") == 0).count()
    matched = approved.where((F.col("payment_count") > 0) & (F.col("approval_difference") == 0)).count()
    print("APPROVED_WITHOUT_PAYMENT", absent, "PAID_AS_APPROVED", matched)
    check((absent, matched) == (155, 308), "Desvío frente a los conteos de siniestros de E03")
    print("SPLIT_RECEIPTS", invoice.where(F.col("payment_count") > 1).count())
    print("SPLIT_SETTLEMENTS", claim.where(F.col("payment_count") > 1).count())
    print("SHARED_BASE_ROWS", commission.where(F.col("commissions_on_payment") > 1).count())
    print("APPROVED_ZERO_NO_PAYMENT", approved.where(
        (F.col("payment_count") == 0) & (F.col("approved_amount") == 0)).count())
    print("ZERO_PAID_WITH_MOVEMENT", claim.where(
        (F.col("payment_count") > 0) & (F.col("paid_amount") == 0)).count())
    print("COMMISSION_SCALE_CHANGED", commission.where(
        F.col("unrounded_amount") != F.col("expected_amount")).count())
    print("AGENT_NOT_EVALUABLE", commission.where(F.col("agent_check") == "NOT_EVALUABLE").count())
    for label, frame, flags in [
        ("invoice", invoice, ["premium_mismatch", "term_mismatch", "outside_window"]),
        ("claim", claim, ["decision_mismatch", "invalid_approval", "chronology_mismatch",
                          "payment_before_assessment"]),
        ("commission", commission, ["commission_before_payment"]),
    ]:
        counts = frame.agg(*(F.count(F.when(F.col(col), 1)).alias(col) for col in flags)).first()
        print("WARNINGS", label, counts.asDict())


def expected_outputs():
    sources_by_name = verify_sources()
    outputs = {}
    for table, (_, _, sql, _) in OUTPUTS.items():
        result = (spark.sql(sql.format(silver=SILVER))
                  .withColumn("_silver_fingerprint", F.lit(APPROVED_SILVER))
                  .withColumn("_ruleset", F.lit(RULESET))
                  .withColumn("currency_status", F.lit("UNSPECIFIED")))
        check_conservation(table, result, sources_by_name)
        outputs[table] = result
    show_findings(outputs)
    return outputs


# COMMAND ----------

def inspect_reconciliation(table, expected):
    name = destination(table)
    if not spark.catalog.tableExists(name):
        return None
    expected_rows = FILES[OUTPUTS[table][1]]["rows"]
    before = table_state(name, expected_rows)
    target = spark.table(name)
    fields = [(c.name, c.dataType) for c in expected.schema.fields]
    check([(c.name, c.dataType) for c in target.schema.fields] == fields, f"Esquema incompatible: {name}")
    delta = expected.exceptAll(target).unionByName(target.exceptAll(expected))
    check(not delta.take(1), f"Contenido, multiplicidad o evidencia distintos: {name}")
    check(before == table_state(name, target.count()), f"Conteo o versión inestable: {name}")
    return before


def create_reconciliation(table, frame):
    name = destination(table)
    view = f"recon_input_{uuid4().hex}"
    frame.createTempView(view)
    try:
        spark.sql(f"CREATE TABLE {name} USING DELTA AS SELECT * FROM {view}").collect()
    finally:
        spark.catalog.dropTempView(view)


def reconciliation_pass(read_only=False):
    frames = expected_outputs()
    # Resolver TODOS los conflictos antes del primer CTAS, incluso el último destino.
    existing = {}
    for table, frame in frames.items():
        state = inspect_reconciliation(table, frame)
        if state is not None:
            existing[table] = state
    missing = sorted(set(OUTPUTS) - set(existing))
    print("E04_PREFLIGHT", "existentes", sorted(existing), "faltan", missing)
    check(not read_only or not missing, "Conciliación incompleta")
    silver_guard()
    actions = Counter()
    results = {}
    for table, frame in frames.items():
        if table in existing:
            state = existing[table]
            action = "VALIDATED" if read_only else "SKIPPED"
        else:
            create_reconciliation(table, frame)
            state = inspect_reconciliation(table, frame)
            check(state is not None, f"CTAS sin tabla visible: {table}")
            action = "CREATED"
        results[table] = state
        actions[action] += 1
        print(table, action, state["rows"], "version", state["version"], state["operation"])
    silver_guard()
    check(set(results) == set(OUTPUTS), "Faltan destinos")
    print("E04_FINGERPRINT", snapshot_hash(results))
    print("CREATED", actions["CREATED"], "SKIPPED", actions["SKIPPED"], "VALIDATED", actions["VALIDATED"])
    return results, actions


def run_reconciliation_twice():
    first, _ = reconciliation_pass()
    second, actions = reconciliation_pass()
    check(actions == {"SKIPPED": 3} and first == second, "Versiones o identidades inestables")
    print("E04_IDEMPOTENCY_OK 3 SKIPPED | 0 cambios de versión")
