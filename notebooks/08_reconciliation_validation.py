# Databricks notebook source
# MAGIC %md
# MAGIC # E04 · Validación independiente de solo lectura
# MAGIC Recalcular desde Silver, contrastar las tres tablas y comparar la huella con ambas pasadas de 07.

# COMMAND ----------

# MAGIC %run ./00_bronze_contract

# COMMAND ----------

# MAGIC %run ./03_silver_contract

# COMMAND ----------

# MAGIC %run ./03_silver_quality

# COMMAND ----------

# MAGIC %run ./06_reconciliation_queries

# COMMAND ----------

# MAGIC %run ./06_reconciliation_controls

# COMMAND ----------

verified, reconciliation_actions = reconciliation_pass(read_only=True)
check(reconciliation_actions == {"VALIDATED": 3}, "Verificación incompleta")
print("E04_VALIDATION_OK 3 VALIDATED")
