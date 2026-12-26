-- Databricks notebook source
-- Ejecutar primero esta celda en Serverless. Ante un error, detenerse aquí.
CREATE CATALOG IF NOT EXISTS automotive_insurance;

-- COMMAND ----------

CREATE SCHEMA IF NOT EXISTS automotive_insurance.landing;

-- COMMAND ----------

CREATE VOLUME IF NOT EXISTS automotive_insurance.landing.insurance_source;

-- COMMAND ----------

-- Un volumen externo existente debe bloquear el resto de la preparación.
SELECT assert_true(count(*) = 1 AND max(volume_type) = 'MANAGED',
                   'Se requiere el volumen administrado insurance_source') AS managed_check
FROM automotive_insurance.information_schema.volumes
WHERE volume_catalog = 'automotive_insurance'
  AND volume_schema = 'landing' AND volume_name = 'insurance_source';

-- COMMAND ----------

CREATE SCHEMA IF NOT EXISTS automotive_insurance.bronze;

-- COMMAND ----------

SELECT volume_catalog, volume_schema, volume_name, volume_type,
       EXISTS (SELECT 1 FROM automotive_insurance.information_schema.schemata
               WHERE schema_name = 'bronze') AS bronze_ready
FROM automotive_insurance.information_schema.volumes
WHERE volume_schema = 'landing' AND volume_name = 'insurance_source';
