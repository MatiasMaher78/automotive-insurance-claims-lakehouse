# Databricks notebook source
# MAGIC %md
# MAGIC # Validación independiente de solo lectura
# MAGIC Ejecutar después de 01. Comparar la huella final con las dos obtenidas en 01.

# COMMAND ----------

# MAGIC %run ./00_bronze_contract

# COMMAND ----------

def validate_snapshot():
    frames = sources()
    results = {}
    for table, frame in frames.items():
        require(spark.catalog.tableExists(qualified(table)), f"Falta {table}")
        result = validate_table(table, frame)
        results[table] = result
        print(table, "VALIDATED", result["rows"], "version", result["version"],
              "última operación", result["operation"])
    evidence(results)


validate_snapshot()
