# Databricks notebook source
# MAGIC %md
# MAGIC # E05 · Gold
# MAGIC Dos pasadas para la misma instantánea. Un único escritor.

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

run_gold_twice()
