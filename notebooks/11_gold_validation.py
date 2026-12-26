# Databricks notebook source
# MAGIC %md
# MAGIC # E05 · Gold
# MAGIC Validación de solo lectura de las ocho tablas.

# COMMAND ----------

# MAGIC %run ./00_bronze_contract

# COMMAND ----------

# MAGIC %run ./03_silver_contract

# COMMAND ----------

# MAGIC %run ./03_silver_quality

# COMMAND ----------

# MAGIC %run ./09_gold_model

# COMMAND ----------

# MAGIC %run ./09_gold_controls

# COMMAND ----------

verified_gold, gold_counts = gold_pass(read_only=True)
check(gold_counts == {"VALIDATED": 8}, "Validación incompleta")
print("E05_VALIDATION_OK 8 VALIDATED")
