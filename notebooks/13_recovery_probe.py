# Databricks notebook source
# E06 · Sonda aislada. Lakeflow inyecta los parámetros del notebook como widgets.
stage = dbutils.widgets.get("stage")
flag = dbutils.widgets.get("inject_failure")

if stage not in ("start", "controlled_failure", "downstream_validation"):
    raise ValueError("E06_INVALID_STAGE")
if flag not in ("true", "false"):
    raise ValueError("E06_INVALID_FLAG")

if stage == "controlled_failure" and flag == "true":
    raise RuntimeError("E06_INTENTIONAL_FAILURE")

print("E06_PROBE_OK", stage)
