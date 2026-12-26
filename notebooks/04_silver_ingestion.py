# Databricks notebook source
# MAGIC %md
# MAGIC # Silver · preflight y dos pasadas
# MAGIC Una sola sesión de escritura. El esquema silver debe estar creado y autorizado.

# COMMAND ----------

# MAGIC %run ./00_bronze_contract

# COMMAND ----------

# MAGIC %run ./03_silver_contract

# COMMAND ----------

# MAGIC %run ./03_silver_quality

# COMMAND ----------

run_silver_twice()
