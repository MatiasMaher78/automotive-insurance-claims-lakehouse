# Databricks notebook source
# MAGIC %md
# MAGIC # Silver · controles y publicación
# MAGIC Requiere 00_bronze_contract y 03_silver_contract. Solo define funciones.

# COMMAND ----------

from pyspark.sql import functions as F


def table_state(name, rows):
    kind = spark.sql(f"DESCRIBE TABLE EXTENDED {name}").collect()
    props = {r[0].strip(): r[1] for r in kind if r[0]}
    check(props.get("Type") == "MANAGED" and props.get("Provider", "").lower() == "delta",
          f"Se requiere una tabla Delta administrada: {name}")
    detail = spark.sql(f"DESCRIBE DETAIL {name}").select("format", "id").first()
    entry = latest(name)
    check(detail["format"] == "delta" and detail["id"] and entry is not None, f"Historial: {name}")
    return dict(rows=rows, version=entry.version, operation=entry.operation, identity=detail["id"])


def bronze_state():
    state = {}
    for table, spec in FILES.items():
        name = qualified(table)
        # Acotar el conteo si la fuente excede el contrato. La huella usa filas observadas.
        observed = spark.table(name).limit(spec["rows"] + 1).count()
        state[table] = table_state(name, observed)
    check_snapshot(state)
    print("E02_FINGERPRINT", snapshot_hash(state))
    return state


def check_schema(frame, expected, label):
    # Delta CTAS puede exponer campos nullable. La obligatoriedad se controla en los datos.
    actual = [(field.name, field.dataType.simpleString().upper()) for field in frame.schema.fields]
    check(actual == list(expected.items()), f"Esquema o posición incorrecta: {label}")


def convert(column, kind):
    if kind == "STRING":
        return F.col(column)
    return F.expr(f"try_cast(`{column}` AS {kind})")


def bad_value(table, column, kind, raw, typed):
    if kind == "STRING":
        return ~raw.isin(*DOMAINS[f"{table}.{column}"])
    # Rechazar la escala sobrante incluso si el motor lograría redondear el valor.
    invalid = ~raw.rlike(r"\A" + FORMATS[kind] + r"\z") | typed.isNull()
    if kind in ("DATE", "INT", "BIGINT"):
        invalid = invalid | ~typed.cast("string").eqNullSafe(raw)
    return invalid


def count_bad(condition):
    return F.count(F.when(condition, 1))


def evaluate_stats(table, row, dq):
    dq.metric("INFO", table + ".rows", row["rows"])
    dq.metric("ERROR", table + ".count_delta", abs(row["rows"] - FILES[table]["rows"]))
    dq.metric("ERROR", table + ".pk_missing_or_repeated", row["rows"] - row["keys"])
    dq.metric("ERROR", table + ".metadata", row["bad_meta"] + int(row["batches"] != 1))
    for col in SCHEMAS[table]:
        for problem in ("empty_", "invalid_"):
            failures = row[problem + col]
            if failures:
                dq.metric("ERROR", f"{table}.{problem}{col}", failures)


def type_and_check(table, raw, dq):
    spec = FILES[table]
    fields = SCHEMAS[table]
    check_schema(raw, {**dict.fromkeys(fields, "STRING"), **PROVENANCE}, qualified(table))
    typed = {name: convert(name, kind) for name, kind in fields.items()}
    stats = [F.count("*").alias("rows"), F.countDistinct(typed["id"]).alias("keys"),
             F.countDistinct("_ingested_at").alias("batches")]
    for col, kind in fields.items():
        value = F.col(col)
        empty = value.isNull() | value.rlike(r"\A\s*\z")
        stats.append(count_bad(empty).alias("empty_" + col))
        stats.append(count_bad(bad_value(table, col, kind, value, typed[col])).alias("invalid_" + col))

    stamp = F.col("_ingested_at")
    invalid_meta = (~F.col("_source_file").eqNullSafe(F.lit(file_path(table)))
                    | ~F.col("_source_sha256").eqNullSafe(F.lit(spec["sha256"]))
                    | stamp.isNull() | (stamp > F.current_timestamp()))
    row = raw.agg(*stats, count_bad(invalid_meta).alias("bad_meta")).first()
    evaluate_stats(table, row, dq)

    # Límite explícito para este lote pequeño. Solo salen al log las métricas.
    rows = raw.select(*fields).limit(spec["rows"] + 1).collect()
    dq.metric("ERROR", table + ".digest", int(rows_digest(rows) != ROW_DIGESTS[table]))
    frame = raw.select(*(v.alias(c) for c, v in typed.items()), *PROVENANCE)
    check_schema(frame, {**fields, **PROVENANCE}, silver_name(table))
    dq.metric("ERROR", table + ".row_loss", abs(frame.count() - row["rows"]))
    return frame


def check_relations(frames, dq):
    for table, refs in REFERENCES.items():
        for column, target in refs.items():
            parent, key = target.split(".")
            children = frames[table].select(column)
            parents = frames[parent].select(F.col(key).alias(column))
            orphans = children.join(parents, [column], "left_anti").count()
            dq.metric("ERROR", f"{table}.{column}.orphans", orphans)


def describe_snapshot(frames, dq):
    # Solo claves y cardinalidades. Ningún importe participa en una unión.
    vehicles = frames["vehicles"].groupBy("policy_id").count()
    policies = frames["policies"].select(F.col("id").alias("policy_id"))
    approved = frames["claims"].where(F.col("status") == "approved").select(F.col("id").alias("claim_id"))
    paid = frames["claim_payments"].select("claim_id")
    dq.finding("policies_without_vehicle",
               policies.join(vehicles.select("policy_id"), ["policy_id"], "left_anti").count())
    dq.finding("policies_with_multiple_vehicles", vehicles.where(F.col("count") > 1).count())
    dq.finding("approved_without_payment", approved.join(paid, ["claim_id"], "left_anti").count())


def prepare_silver():
    check_contract()
    bronze_state()
    dq = Quality()
    frames = {}
    for table in SCHEMAS:
        # Solo se acepta el estado actual de E02. Evitar depender de la retención de time travel.
        raw = spark.table(qualified(table))
        frames[table] = type_and_check(table, raw, dq)
    check_relations(frames, dq)
    dq.gate()
    describe_snapshot(frames, dq)
    print("PREFLIGHT_OK 10 tablas | 55 columnas | 73434 filas | 10 FK")
    return frames


# COMMAND ----------

def inspect_silver(table, expected):
    name = silver_name(table)
    if not spark.catalog.tableExists(name):
        return None
    state = table_state(name, FILES[table]["rows"])
    actual = spark.table(name)
    check_schema(actual, {**SCHEMAS[table], **PROVENANCE}, name)
    # Comparación por posición, con multiplicidad e incluyendo los tres metadatos.
    missing = expected.exceptAll(actual)
    extra = actual.exceptAll(expected)
    check(not missing.unionByName(extra).take(1), f"Diferencia de contenido o procedencia: {name}")
    check(state == table_state(name, actual.count()), f"Conteo o historial inestable: {name}")
    return state


def silver_pass(read_only=False):
    frames = prepare_silver()
    existing = plan_snapshot(frames, inspect_silver, read_only)
    bronze_state()
    results = {}
    actions = Counter()
    for table, frame in frames.items():
        if table in existing:
            state = existing[table]
            action = "VALIDATED" if read_only else "SKIPPED"
        else:
            create_exclusive(table, frame)
            state = inspect_silver(table, frame)
            check(state is not None, f"CTAS sin tabla visible: {table}")
            action = "CREATED"
        results[table] = state
        actions[action] += 1
        print(table, action, state["rows"], "version", state["version"], state["operation"])
    bronze_state()
    check(sum(r["rows"] for r in results.values()) == 73434, "Total de Silver")
    print("E03_FINGERPRINT", snapshot_hash(results))
    print("SILVER_OK 10 MANAGED DELTA | 73434 filas | 0 diferencias")
    return results, actions


def run_silver_twice():
    print("PASADA 1")
    first, counts = silver_pass()
    print("CREATED", counts["CREATED"], "SKIPPED", counts["SKIPPED"])
    print("PASADA 2")
    second, actions = silver_pass()
    print("CREATED", actions["CREATED"], "SKIPPED", actions["SKIPPED"])
    check(actions == {"SKIPPED": 10} and first == second, "Cambios en segunda pasada")
    print("SILVER_IDEMPOTENCY_OK 10 SKIPPED | 0 cambios de versión")
