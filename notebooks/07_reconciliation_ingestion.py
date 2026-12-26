# Databricks notebook source
# MAGIC %md
# MAGIC # E04 · Conciliación financiera
# MAGIC Ejecutar una vez tras el setup y la aprobación. Incluye dos pasadas exclusivas.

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

run_reconciliation_twice()
