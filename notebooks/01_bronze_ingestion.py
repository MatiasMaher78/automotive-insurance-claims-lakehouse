# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze · dos ejecuciones consecutivas del mismo snapshot
# MAGIC Usar Run All una vez. Evitar cargas o escrituras concurrentes.

# COMMAND ----------

# MAGIC %run ./00_bronze_contract

# COMMAND ----------

from uuid import uuid4


def ingest_once():
    frames = sources()
    existing = {}
    # Validar todas las tablas visibles antes de la primera escritura.
    for table, frame in frames.items():
        if spark.catalog.tableExists(qualified(table)):
            existing[table] = validate_table(table, frame)

    results = {}
    actions = Counter()
    for table, frame in frames.items():
        if table in existing:
            action = "SKIPPED"
            result = existing[table]
        else:
            spec = FILES[table]
            bronze = (frame.withColumn("_source_file", F.lit(file_path(table)))
                      .withColumn("_source_sha256", F.lit(spec["sha256"]))
                      .withColumn("_ingested_at", F.current_timestamp()))
            # Si otro proceso creó la tabla durante el preflight, fallar sin reemplazarla.
            view = f"bronze_source_{uuid4().hex}"
            bronze.createTempView(view)
            try:
                spark.sql(
                    f"CREATE TABLE {qualified(table)} USING DELTA AS SELECT * FROM {view}"
                ).collect()
            finally:
                spark.catalog.dropTempView(view)
            action = "CREATED"
            result = validate_table(table, frame)
        results[table] = result
        actions[action] += 1
        print(table, action, result["rows"], "version", result["version"], result["operation"])
    evidence(results)
    print("CREATED", actions["CREATED"], "SKIPPED", actions["SKIPPED"])
    return results, actions


# COMMAND ----------

def run_snapshot_twice():
    print("EJECUCIÓN 1")
    first, _ = ingest_once()
    print("EJECUCIÓN 2")
    second, actions = ingest_once()
    require(actions["SKIPPED"] == 10 and not actions["CREATED"], "Escritura en segunda pasada")
    require(first == second, "Cambió la identidad o versión Delta entre ejecuciones")
    print("IDEMPOTENCY_OK 10 SKIPPED | 0 cambios de versión")


run_snapshot_twice()
