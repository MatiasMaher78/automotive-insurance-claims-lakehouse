# Databricks notebook source
# MAGIC %md
# MAGIC # Silver · validación de solo lectura
# MAGIC Comparar la huella con las dos impresas por 04.

# COMMAND ----------

# MAGIC %run ./00_bronze_contract

# COMMAND ----------

# MAGIC %run ./03_silver_contract

# COMMAND ----------

# MAGIC %run ./03_silver_quality

# COMMAND ----------

validated, actions = silver_pass(read_only=True)
check(actions == {"VALIDATED": 10}, "Validación incompleta")
print("SILVER_VALIDATION_OK 10 VALIDATED")
