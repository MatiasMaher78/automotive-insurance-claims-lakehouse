# Estado vigente · E07 · Preparado para revisión de ChatGPT Web

**Último cierre aprobado · E06.** Se trabajó en `main` sobre `9ebe403`. El [informe técnico E07](docs/testing_review_07.md) documenta el diseño de testing y la [configuración de CI](.github/workflows/ci.yml). La decisión de aceptación de E07 y la primera ejecución de GitHub Actions quedan pendientes.

**Resultados locales.** Pasaron las 85 pruebas originales juntas. De ellas, 84 son portables y una de Silver contrasta el corte local. Las 84 más 35 controles nuevos dan 119 pruebas aprobadas en la copia limpia sin omisiones. El [control local de Silver](tests/check_silver_snapshot.py) pasó por separado. También se verificaron localmente los perfiles de conciliación y Gold sobre los archivos preparados.

**Límites de la evidencia.** La verificación de sintaxis, los dobles de Spark y las pruebas SQLite aportan evidencia local. La ejecución previa de Databricks sigue documentada en los informes E02–E06. E07 cotejó las cuatro huellas guardadas y preservó las definiciones existentes. La discrepancia histórica sobre el reintento del laboratorio permanece documentada.

**Punto de continuación.** Revisar el ZIP de E07 y la matriz de criterios. Cualquier commit, push o publicación requiere autorización. El workflow se limita a verificaciones. Las modificaciones de Databricks se rigen por el procedimiento manual propuesto y requieren autorización independiente.

## Antecedentes del Entregable 06 · PASS

ChatGPT Web aprobó el [cierre de Databricks Jobs & Orchestration](docs/orchestration_review_06.md). `automotive_insurance_lakehouse` terminó `Succeeded` en 18m 57s con cinco tareas secuenciales bajo demanda, Serverless y concurrencia máxima de uno. El cotejo de cinco salidas confirmó las cuatro huellas aprobadas y la conservación de las versiones. El inventario independiente confirmó 31 tablas Managed Delta con 254.323 filas y 31 resultados `OK`.

**Recuperación aislada.** `automotive_insurance_recovery_test` terminó `Succeeded` mediante `Repair run` en 1m 42s acumulados, con cero filas escritas. Solo se repararon `controlled_failure` y `downstream_validation`. `start` mantuvo su resultado inicial.

**Retries.** La tarea central tuvo dos intentos fallidos antes de la reparación. Se observó un retry automático frente a los cero previstos en la [plantilla local](jobs/automotive_insurance_recovery_lab.json). La causa quedó sin confirmar. Los intentos efectivos del principal siguen sin verificar. Las 23 pruebas locales específicas pertenecen al informe previo.

## Antecedentes del Entregable 05 · PASS

ChatGPT Web aprobó Gold con las evidencias reales de Databricks y el recálculo de los siete CSV de [12_gold_analytics](notebooks/12_gold_analytics.sql). El [informe E05](docs/gold_review_05.md) reúne la ejecución, la validación y los totales. El [contrato dimensional](docs/gold_contract_05.md) documenta el modelo y los 15 KPI cubiertos por las siete consultas.

**Corte aprobado.** `automotive_insurance.gold` contiene ocho tablas Managed Delta con 71.060 filas, 3.949 en tres dimensiones y 67.111 en cinco hechos. El calendario va del 2023-01-01 al 2026-06-30. Se comprobaron diez roles temporales y siete sumas de control. Ocho creaciones, ocho omisiones en la segunda pasada y ocho validaciones independientes. Todas las tablas conservaron la versión 0.

```text
E05_FINGERPRINT = 31a7b0adc8cd8e432a32c6cd87461f8c8ae584985618ebf2bb850f49a69d5395
```

**Interpretación.** La tasa de cobro completo del 91,9282 % usa facturas como denominador. Se analizan por separado los 155 siniestros aprobados sin pago y las 121 liquidaciones registradas por cero. La moneda y la identidad del agente continúan sin confirmar.

## Antecedentes del Entregable 04 · PASS

ChatGPT Web aprobó el cierre de Financial Reconciliation sobre evidencia real de Databricks. El [informe de E04](docs/financial_review_04.md) conserva las huellas de Silver y conciliación, los resultados por estado, los siete importes y el historial. El [contrato financiero](docs/financial_contract_04.md) fija claves, fórmulas, limitaciones y reglas de comparación.

**Destino validado.** En `automotive_insurance.reconciliation` hay tres tablas Delta administradas a versión 0. Las 33.078 facturas, 650 siniestros y 2.667 comisiones suman 36.395 registros. Confirmados siete controles de conservación, diez relaciones sin huérfanos y cero advertencias financieras o temporales. La segunda pasada validó los tres destinos existentes y omitió su escritura. El notebook 08 validó los tres en modo de lectura. Cada huella se mantuvo igual durante las tres ejecuciones.

**Decisiones vigentes.** Cobros e indemnizaciones se agrupan por su propia cabecera. Se conservan 2.670 facturas sin pago y 155 siniestros aprobados sin movimiento. Hay 121 movimientos de pago por cero. El importe aprobado ya contempla la franquicia. La tasa `commissions.rate` se interpreta como porcentaje del cobro asociado únicamente bajo la regla publicada para este dataset. El redondeo alteró el valor teórico en 1.694 casos y los 2.667 importes registrados coincidieron con el esperado a escala dos.

**Límites.** Moneda desconocida e identidad del vendedor no evaluable en las 2.667 comisiones. Se conserva el estado original de comisiones pagadas y pendientes.

## Antecedentes del Entregable 03 · PASS

**Silver validado en Databricks Free Edition.** El usuario comunicó la evaluación favorable de ChatGPT Web sobre los resultados reales. El [informe de Silver](docs/silver_review_03.md) contiene las huellas aprobadas de ambas capas y el [contrato](docs/silver_contract_03.md) describe las 55 columnas y sus reglas.

`automotive_insurance.silver` reúne diez tablas administradas Delta, 73.434 registros y diez relaciones verificadas. Se reportaron 60 controles críticos sin incumplimientos, cero diferencias, pérdidas, huérfanos, PK nulas o duplicadas y errores de procedencia. La segunda pasada omitió las diez tablas y mantuvo sus versiones en 0. El notebook 05 validó las diez en modo de lectura. Las huellas de ambas capas se mantuvieron estables en las tres ejecuciones.

El [setup de Silver](notebooks/03_silver_setup.sql) conserva el paso que resolvió `SCHEMA_NOT_FOUND`. En E03 se confirmaron 863 pólizas sin vehículo, 825 con varios y 155 siniestros aprobados sin pago. El cierre E04 resolvió la interpretación de la tasa para la selección sintética.

## Antecedentes del Entregable 02 · PASS

La ingesta Bronze se ejecutó en Databricks Free Edition con Serverless y Unity Catalog. Los diez CSV de Insurance Sample Database v2 100K Auto pasaron el control SHA-256. El volumen administrado es `automotive_insurance.landing.insurance_source`. El esquema `automotive_insurance.bronze` contiene diez tablas Delta administradas con 73.434 registros.

Se resolvió el rechazo de `errorifexists` con una vista temporal y CTAS exclusivo. La segunda pasada omitió las diez tablas y conservó la versión 0 de cada una. El control independiente devolvió `SNAPSHOT_OK` con cero diferencias de contenido y cero PK duplicadas. Ambas huellas observadas coinciden. Falta la salida de la primera pasada exitosa y su huella. La [bitácora de cierre](reports/bronze_validation_02.md) distingue los resultados reales de los simulados.

La revisión de E02 fijó Bronze como fuente de solo lectura de E03. Se preservan los hallazgos documentados en E01 sobre la cardinalidad de vehículos, los pagos y las franquicias.

## Antecedentes del Entregable 01

# Contexto de coordinación · Automotive Insurance Claims Lakehouse

**Cierre del Entregable 01**. Fuente definitiva aprobada: [Insurance Sample Database v2, edición 100K](https://databasesample.com/datasets/insurance-sample-database), datos sintéticos bajo CC0 1.0. Se completó la preparación local. El Entregable 02 utilizó la selección aprobada para la primera carga.

## Material de trabajo vigente

- Raíz: `C:\dev\Proyectos\automotive-insurance-claims-lakehouse`.
- Original completo: `data/raw/insurance_v2_100k/csv.zip`, 31 tablas, 255.185 registros.
- El paquete local de 10 CSV individuales en `data/prepared/insurance_v2_100k_auto/` fue la entrada de Bronze. El ZIP preparado se conserva localmente.
- Verificación: `python prepare_auto.py` y `reports/insurance_v2_100k.json`. El informe identifica cada columna, tipo, clave, conteo y huella. README.md detalla las relaciones y PROJECT_MEMORY.md documenta las pruebas.
- La licencia de la fuente actual es [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). El proveedor permite reutilizar los datos sin atribución según sus [términos](https://databasesample.com/terms-of-service). La revisión de CC BY pertenece al historial del Entregable 00. El uso futuro de Free Edition sigue sujeto a los [términos del servicio](https://www.databricks.com/legal/databricks-free-edition) para práctica personal sin fines de lucro.

## Decisiones que afectan el modelo futuro

La categoría Auto incluye Motorcycle. Las 2.667 pólizas se determinan por categoría y plan. Se conservan las 863 sin vehículo asociado. Hay 825 con varios vehículos y el siniestro solo referencia la póliza. Para mantener la granularidad del siniestro, evitar atribuir el mismo importe a todos los vehículos.

`payments` contiene 30.408 cobros de facturas. `claim_payments` registra 308 indemnizaciones. Las comisiones referencian un pago de prima y una póliza. En v2 el importe pagado del siniestro coincide con el aprobado en la evaluación. Volver a descontar la franquicia subestimaría la indemnización. Quedan 155 siniestros aprobados sin pago. Esta selección carece de un campo explícito de reserva.

El paquete conserva las claves técnicas internas y excluye identificadores personales, códigos de negocio, referencias financieras y texto libre. La ingesta Bronze utilizó las columnas y huellas del informe aprobado.

## Archivo histórico · Entregable 00

La evaluación y las decisiones que siguen corresponden a la primera fuente, conservada íntegramente para trazabilidad.

## Contexto de coordinación · Automotive Insurance Claims Lakehouse

**Estado al cierre del Entregable 00**. Fuente validada para práctica local. La siguiente fase requiere autorización del responsable del proyecto. Ruta de trabajo en Windows: `C:\dev\Proyectos\automotive-insurance-claims-lakehouse`.

## Evidencia disponible

GenerateRealData atribuye el origen de [Synthetic Auto Insurance Policies and Claims v1](https://www.kaggle.com/datasets/generaterealdata/synthetic-auto-insurance-claims) a su generador sintético. Datos sujetos a [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Originales intactos en `data/raw/`. Estadísticas locales en `reports/source_profile.json`. README.md contiene los 42 campos y PROJECT_MEMORY.md registra el procedimiento.

Los conteos publicados y locales coinciden. Hay 30.000 titulares, 37.000 vehículos, 37.000 pólizas, 50.000 siniestros y 38.843 pagos. CSV y SQLite coinciden fila por fila. Los 35 controles del proveedor dieron cero. La fuente es una instantánea con un pago por siniestro pagado. Queda pendiente definir cómo tratar pagos parciales y cambios de estado si se incorporan otras fuentes.

## Decisión pendiente antes de una carga

El aprendizaje personal y sin fines de lucro encaja en principio con la sección 3.1 de los [términos de Databricks Free Edition](https://www.databricks.com/legal/databricks-free-edition). Las secciones 3.4, 4 y 6 exigen derechos suficientes, describen protección limitada en un entorno compartido y otorgan al servicio una licencia mundial, perpetua e irrevocable que incluye redistribución, relicencia y usos para entrenamiento de IA.

La [sección 2(a)(1) de CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode.en) excluye la sublicencia. La sección 2(a)(5) prevé una oferta directa del licenciante a los destinatarios. Queda por aclarar si el usuario puede otorgar todos los derechos solicitados por Free Edition sobre estos datos. Antes de transferirlos, confirmar esa compatibilidad con el titular o recabar permiso específico. Retirar campos reduce la exposición y deja abierta la cuestión de derechos. Esta revisión es preliminar.

La [documentación de Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) indica cómputo serverless, cuotas de uso, salida a internet restringida, un workspace y un metastore, y hasta cinco tareas de Jobs simultáneas. El proyecto sigue en local. La prueba histórica de Spark de otro proyecto queda fuera de este entregable.

## Propuesta de minimización para revisión

| Tabla | Excluir de una futura proyección | Conservar por su función |
|---|---|---|
| policyholders | full_name, date_of_birth, city, zip_code, licensed_since, credit_band | policyholder_id y state para relaciones y ubicación |
| vehicles | vin, market_value, make, model, model_year, body_type | vehicle_id para comprobar la relación con pólizas |
| policies | policy_number | Claves técnicas, cobertura, deducible, prima, vigencia y estado |
| claims | claim_number | Claves técnicas, fechas, estado geográfico, riesgo, estado e importes |
| claim_payments | payee y method | payment_id, claim_id, paid_on y amount |

No aparecen columnas de teléfono o correo electrónico en los cinco esquemas. Excluir cualquier contacto que se incorpore en futuras versiones. Los códigos de destinatario y método son categorías. Se propone descartarlos por falta de uso inicial. Conservar los identificadores técnicos sintéticos necesarios para uniones y deduplicación. Los controles sobre campos excluidos se pueden repetir en local.

## Próxima decisión

Tras resolver los derechos y recibir autorización, acordar la lista de columnas y el contrato de entrada, con fechas ISO, importes decimales, claves y granularidad. Después planificar una primera validación propia en Databricks Free Edition con Unity Catalog, PySpark, Spark SQL y Delta Lake. Bronze, Silver, Gold, pytest, Jobs, GitHub Actions y la extensión con Airflow son objetivos posteriores.
