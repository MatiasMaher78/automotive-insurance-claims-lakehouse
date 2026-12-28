# Automotive Insurance Claims Lakehouse

## E07 · Testing, integración continua y reproducibilidad

**Revisión local completada. GitHub Actions pendiente.** Desde una copia limpia con Python 3.13.4 y dependencias instaladas sin índice de paquetes, **119 pruebas pasaron**. En la copia autorizada se ejecutó por separado el control de Silver que comprueba los diez CSV y el manifiesto de E01. El [informe E07](docs/testing_review_07.md) explica cómo las 85 pruebas originales se distribuyen entre las 84 portables, el control local y los 35 casos nuevos.

### Ejecutar los controles portables

Desde la raíz del repositorio con Git y CPython 3.13.4, en PowerShell:

```powershell
python -m venv .venv-e07
$py = ".\.venv-e07\Scripts\python.exe"
& $py -I -B -X utf8 tools/check_repository.py
& $py -m pip install --require-hashes --only-binary=:all: -r requirements-test.txt
& $py -m pip check
& $py -B -X utf8 -m pytest -q -ra
```

El [workflow](.github/workflows/ci.yml) prepara el entorno y ejecuta las verificaciones en cada push, pull request o lanzamiento manual autorizado. Las pruebas usan dobles de componentes, SQLite en memoria y fixtures sintéticos. La validación incluye la compilación de notebooks, la lectura de SQL y los dos contratos JSON de Jobs. La primera ejecución en un runner de GitHub sigue pendiente.

- [Reproducción en Windows y Linux](docs/testing_review_07.md#reproducción-desde-la-raíz) · [Dependencias fijadas](requirements-test.txt) · [Pruebas de activos](tests/test_ci_assets.py)
- [Controles locales con los CSV](docs/testing_review_07.md#controles-optativos-con-el-corte-local) · [Control de privacidad](tools/check_repository.py)
- [Procedimiento manual de actualización en Databricks](docs/testing_review_07.md#actualización-controlada-de-databricks)

### Competencias profesionales

Clasificar evidencia por entorno y riesgo, conservar los controles del corte y fijar criterios de aceptación y reversión para las revisiones de código.

### Skills técnicas

Pytest, unittest, entornos virtuales, instalación por hashes, GitHub Actions, análisis estático de notebooks y validación de JSON y dependencias.

## Entregable 06 · Databricks Jobs & Orchestration · PASS

El Job `automotive_insurance_lakehouse` encadenó cinco tareas bajo demanda en Serverless y terminó en **18m 57s** con estado `Succeeded`. El cotejador confirmó las cinco salidas y las cuatro huellas de E02 a E05. El inventario SQL independiente verificó **31 tablas Managed Delta, 254.323 filas y 31 controles OK**. Las dos pasadas de cada ingesta sumaron 62 omisiones y cero creaciones. La última tarea validó ocho tablas Gold en lectura.

En el laboratorio aislado `automotive_insurance_recovery_test`, `Repair run` recuperó `controlled_failure` y `downstream_validation` sin repetir `start`. El ensayo terminó en `Succeeded` con cero filas escritas. La plantilla preveía cero retries y se observó uno automático en la segunda tarea antes de la reparación. Su causa sigue sin determinar.

- [Evidencia real, tiempos y huellas](docs/orchestration_review_06.md) · [Guía de operación](docs/orchestration_runbook_06.md)
- [Job principal](jobs/automotive_insurance_lakehouse.json) · [Plantilla de recuperación](jobs/automotive_insurance_recovery_lab.json) · [Sonda aislada](notebooks/13_recovery_probe.py)
- [Cotejador de salidas e inventario](jobs/check_evidence.py) · [23 pruebas locales específicas](tests/test_orchestration.py) documentadas en la preparación de E06

### Competencias profesionales demostradas

Se establecieron criterios de aceptación para coordinar cinco procesos, evaluar una recuperación selectiva y comunicar una discrepancia de reintentos con su alcance y evidencia.

### Skills técnicas demostradas

Se configuraron dependencias secuenciales en Lakeflow Jobs, cómputo Serverless y parámetros de notebook. Se cotejaron huellas Delta, resultados de calidad y conteos de Unity Catalog con Python y SQL.

## Entregable 05 · Gold y modelado dimensional · PASS

Databricks validó **8 tablas Managed Delta con 71.060 filas** en `automotive_insurance.gold`. Las tres dimensiones de fecha, plan y póliza reúnen 3.949 filas. Los cinco hechos registran 67.111 facturas, cobros, siniestros, liquidaciones y comisiones en sus respectivos granos. La segunda pasada omitió los ocho destinos y la validación independiente confirmó las ocho tablas en versión 0.

ChatGPT Web inspeccionó los siete CSV de resultados y confirmó los totales de las consultas que cubren los 15 KPI. De 33.078 facturas, 30.408 se cobraron por completo (91,9282 % por cantidad). Entre los 463 siniestros aprobados, 155 carecen de pago asociado. Las 308 liquidaciones incluyen 121 movimientos por cero. La moneda sigue sin confirmar y la identidad del agente queda sin evaluar.

- [Cierre y huella Gold](docs/gold_review_05.md) · [Diagrama, contrato y diccionario de KPI](docs/gold_contract_05.md) · [Siete consultas de análisis](notebooks/12_gold_analytics.sql)
- [Esquema](notebooks/09_gold_setup.sql) · [Modelo](notebooks/09_gold_model.py) · [Controles](notebooks/09_gold_controls.py) · [Publicación](notebooks/10_gold_ingestion.py) · [Validación independiente](notebooks/11_gold_validation.py)
- [22 pruebas específicas](tests/test_gold.py) incluidas en las 62 de la suite local del informe previo · [Contraste del corte](tests/check_gold_snapshot.py)

### Competencias profesionales demostradas

Se definieron criterios comunes para medir documentos y movimientos, se conciliaron los totales por proceso y se documentaron las diferencias entre fecha de emisión, cobro, denuncia y liquidación.

### Skills técnicas demostradas

El modelo usa dimensiones compartidas y diez roles de fecha sobre un calendario del 2023-01-01 al 2026-06-30. Spark SQL agrega por proceso antes de relacionar los cinco planes. Los controles PySpark verifican siete sumas financieras, procedencia e idempotencia mediante el historial Delta.

## Entregable 04 · Conciliación financiera · PASS

Databricks validó **36.395 registros** en tres tablas Delta administradas de `automotive_insurance.reconciliation`. Se conservaron las siete sumas de control, se verificaron diez relaciones sin referencias huérfanas y se reportaron cero advertencias financieras o temporales. La segunda pasada omitió las tres tablas. Las tres conservaron la versión 0 y la comprobación independiente validó su contenido.

| Tabla | Una fila por | Resultado de la ejecución |
|---|---|---|
| `invoice_reconciliation` | Factura | 33.078 facturas, 30.408 con cobro completo y 2.670 sin pago vinculado |
| `claim_reconciliation` | Siniestro | 650 siniestros, 308 pagos iguales al aprobado y 155 aprobados sin movimiento |
| `commission_reconciliation` | Comisión | 2.667 comisiones con póliza e importe coincidentes, incluidas las 210 pendientes |

En 1.694 comisiones, el importe teórico cambió al redondearlo a dos decimales. El importe registrado coincide con el esperado en las 2.667. El conjunto permite verificar la tasa en puntos porcentuales del cobro vinculado. Quedan sin confirmar la moneda y la identidad del agente.

- [Informe de cierre, huellas y controles](docs/financial_review_04.md) · [Contrato financiero y esquemas](docs/financial_contract_04.md)
- [Setup SQL](notebooks/06_reconciliation_setup.sql) → [07 · publicación](notebooks/07_reconciliation_ingestion.py) → [08 · validación de solo lectura](notebooks/08_reconciliation_validation.py)
- [Consultas Spark SQL](notebooks/06_reconciliation_queries.py) · [Controles PySpark](notebooks/06_reconciliation_controls.py) · [Regresión local](tests/test_reconciliation.py)

### Competencias profesionales demostradas

La conciliación preserva el grano de cada documento para evitar duplicaciones, distingue la ausencia de pago de un movimiento por cero y separa excepciones de negocio de fallos de proceso. El informe explica hasta dónde llegan las conclusiones sobre mora, indemnizaciones y liquidaciones a agentes.

### Habilidades técnicas demostradas

Se aplicaron agregaciones previas a los joins, ventanas por pago, cálculos `DECIMAL` y redondeo por comisión. La publicación exclusiva por CTAS se verificó en Serverless con huellas de snapshot, comparación multiconjunto en ambos sentidos y control de versiones Delta. Las 20 pruebas locales de E04 cubren casos sintéticos y fallos simulados.

## Entregable 03 · Silver y calidad de datos · PASS

La ejecución real en Databricks Free Edition validó 10 tablas Delta administradas en `automotive_insurance.silver`. Se conservaron las 73.434 filas, las 55 columnas de negocio y los tres metadatos de origen por tabla. Los 60 controles críticos reportados y las 10 relaciones pasaron sin incumplimientos. La comparación independiente encontró cero diferencias de contenido.

La primera pasada creó diez tablas. La segunda omitió las diez y mantuvo la versión 0 de cada una. La validación de solo lectura confirmó el mismo estado. El [informe de cierre](docs/silver_review_03.md) reúne las dos huellas observadas en las tres ejecuciones y distingue la evidencia remota de las 16 pruebas locales. El [contrato por columna](docs/silver_contract_03.md) detalla los tipos y reglas.

Al cierre de E03 se preservaron las pólizas sin vehículo, las que tienen varios y los 155 siniestros aprobados sin pago. E04 confirmó el uso porcentual de `commissions.rate` en la regla del proveedor. La moneda sigue abierta.

### Orden de ejecución de Silver

Con el snapshot Bronze de E02 aprobado, ejecutar el [setup del esquema](notebooks/03_silver_setup.sql) antes de [04_silver_ingestion](notebooks/04_silver_ingestion.py). El notebook 04 hace dos pasadas. [05_silver_validation](notebooks/05_silver_validation.py) realiza la validación independiente. En la misma carpeta de Workspace deben estar el [contrato Bronze](notebooks/00_bronze_contract.py) y los componentes [03_silver_contract](notebooks/03_silver_contract.py) y [03_silver_quality](notebooks/03_silver_quality.py). El setup reproduce el DDL que resolvió `SCHEMA_NOT_FOUND`.

## Entregable 02 · Primera ingesta Bronze

**PASS en Databricks Free Edition.** Se cargaron 73.434 registros en diez tablas administradas Delta. La validación independiente confirmó cero diferencias respecto de los CSV y cero claves primarias duplicadas. La segunda pasada omitió las diez tablas y todas conservaron la versión 0.

La segunda pasada y la validación independiente produjeron la misma huella. Falta la salida completa de la primera pasada exitosa, incluida su huella. El [informe de cierre](reports/bronze_validation_02.md) documenta la evidencia remota, el incidente de Spark Connect y la corrección con CTAS.

### Reproducción en un entorno vacío

Los datos y los informes JSON generados se conservan localmente. El [contrato Bronze](notebooks/00_bronze_contract.py) contiene los esquemas y las huellas de los diez archivos autorizados.

1. Ejecutar [00_unity_catalog_setup.sql](notebooks/00_unity_catalog_setup.sql) en Serverless, empezando por la celda de catálogo. Ante una restricción de catálogo, detenerse.
2. En Catalog Explorer cargar los diez CSV en `/Volumes/automotive_insurance/landing/insurance_source/insurance_v2_100k_auto/`.
3. Importar también [00_bronze_contract.py](notebooks/00_bronze_contract.py) junto con [01_bronze_ingestion.py](notebooks/01_bronze_ingestion.py) y [02_bronze_validation.py](notebooks/02_bronze_validation.py) como notebooks en la misma carpeta de Workspace. Ejecutar 01 una vez con Run All para las dos pasadas completas y después 02 para validar de forma independiente.

El destino es `automotive_insurance.bronze.<tabla>`. Cada tabla administrada Delta conserva las columnas del CSV como STRING y agrega `_source_file` (ruta del volumen), `_source_sha256` (huella hexadecimal) y `_ingested_at` (TIMESTAMP de la creación). El contrato consulta el contenido completo de cada tabla antes de decidir `SKIPPED`. Cualquier discrepancia bloquea la carga. La sección que sigue recoge el estado histórico del Entregable 01.


**Entregable 01 · Preparación local para Databricks**. El proyecto usa [Insurance Sample Database](https://databasesample.com/datasets/insurance-sample-database) v2, edición 100K. El alcance automotor reúne **2.667 pólizas y 650 siniestros**. La carga de estos diez archivos se verificó en el Entregable 02.

Archivos locales en `data/prepared/insurance_v2_100k_auto/` y manifiesto en `reports/insurance_v2_100k.json`. [Bitácora](PROJECT_MEMORY.md) · [Contexto](CHATGPT_PROJECT_CONTEXT.md)

## Fuente definitiva

El proveedor publica los datos bajo [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) y declara que son sintéticos. Sus [términos](https://databasesample.com/terms-of-service) permiten la reutilización incluso comercial sin exigir atribución. El proyecto conserva la referencia por trazabilidad. La edición 100K corresponde a 100.000 facturas. Localmente se verificaron las 31 tablas y 255.185 filas anunciadas. El `data/raw/insurance_v2_100k/csv.zip` queda separado de los archivos de carga.

## Selección automotriz

Se seleccionó `policy_categories.name = 'Auto'` y se siguieron `policy_plans.category_id → policy_categories.id` y `policies.plan_id → policy_plans.id`. Los planes son Auto Basic, Auto Standard, Auto Plus, Auto Premier y Motorcycle. El último aporta 171 pólizas. Cada CSV conserva la granularidad y los valores del original. En cada tabla `id` es la clave primaria local.

| Tabla | Filas de origen | Filas preparadas | Una fila por | Referencias |
|---|---:|---:|---|---|
| policy_categories | 5 | 1 | Categoría | — |
| policy_plans | 25 | 5 | Plan | category_id → policy_categories |
| policies | 8.000 | 2.667 | Póliza | plan_id → policy_plans |
| vehicles | 3.000 | 3.000 | Vehículo | policy_id → policies |
| invoices | 100.000 | 33.078 | Factura | policy_id → policies |
| payments | 92.000 | 30.408 | Cobro de prima | invoice_id → invoices |
| commissions | 8.000 | 2.667 | Comisión | payment_id → payments y policy_id → policies |
| claims | 2.000 | 650 | Siniestro | policy_id → policies |
| claim_assessments | 2.000 | 650 | Evaluación | claim_id → claims |
| claim_payments | 1.000 | 308 | Indemnización | claim_id → claims |
| **Total seleccionado** | **216.030** | **73.434** | | |

Las 21 tablas restantes quedan en el ZIP original. Los cobros de primas e indemnizaciones representan movimientos distintos. Para asociar un vehículo a un siniestro solo se dispone de la póliza. Hay 863 pólizas sin vehículo y 825 con varios. Una unión directa por póliza podría multiplicar importes.

## Contrato de archivos

Los CSV usan UTF-8, coma, cabecera, salto LF y fechas ISO `yyyy-MM-dd`. El informe describe las 55 columnas por tabla, sus claves y los tipos lógicos propuestos para la lectura. Los IDs se validan como BIGINT, año y tasa como INT, importes como DECIMAL(18,2), fechas como DATE y categorías como STRING con vocabulario cerrado. Los importes conservan la representación de origen.

Se conservaron únicamente las claves que conectan estas diez tablas. Se excluyeron nombres personales, contactos, domicilios, VIN, matrículas, números de póliza, factura y siniestro, referencias de pago, destinatarios, notas, descripciones, documentos y claves de clientes, agentes, empresas y peritos. Los nombres de categorías y planes son etiquetas de catálogo.

## Repetir la preparación

Con el ZIP original en `data/raw/insurance_v2_100k/csv.zip`, ejecutar `python prepare_auto.py` desde la raíz del proyecto con Python 3.13.4. El script usa la biblioteca estándar y trabaja en local. Revisa la huella de entrada, valida la proyección en una carpeta temporal y compara cualquier salida existente antes de publicar el paquete local. El ZIP preparado contiene exclusivamente los diez CSV. El informe registra las huellas de origen y salida.

## Archivo histórico · Entregable 00

La siguiente sección conserva la validación de la fuente anterior. La discusión de licencia CC BY 4.0 corresponde únicamente a ese conjunto de datos.

## Automotive Insurance Claims Lakehouse

Proyecto personal de ingeniería de datos para estudiar la relación entre pólizas, siniestros, reservas y pagos de seguros automotores. El Entregable 00 valida los archivos originales en Windows. La evaluación de derechos para una futura carga en Databricks sigue abierta.

## Fuente y atribución

**GenerateRealData, [Synthetic Auto Insurance Policies and Claims](https://www.kaggle.com/datasets/generaterealdata/synthetic-auto-insurance-claims), versión 1**, bajo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). El autor declara que generó todos los registros de forma sintética. Los archivos locales conservan su contenido original. El perfil contiene estadísticas derivadas. [Documentación del proveedor](https://www.generaterealdata.com/blog/insurance-claims-dataset/) · [Esquema y controles](https://github.com/generaterealdata/synthetic-datasets/tree/67f648cd463541f24914ef8a02857741cae10c37/auto-insurance-claims).

La licencia permite copiar, redistribuir y adaptar, incluso con fines comerciales. Al compartir, conservar el crédito, la fuente, el enlace a la licencia y los avisos aplicables, indicar los cambios y evitar sugerir aval del autor o imponer restricciones adicionales. La licencia corresponde a los datos.

## Volumen y granularidad

| Tabla | Publicado | CSV local | SQLite local | Una fila por | PK |
|---|---:|---:|---:|---|---|
| policyholders | 30.000 | 30.000 | 30.000 | Titular | policyholder_id |
| vehicles | 37.000 | 37.000 | 37.000 | Vehículo | vehicle_id |
| policies | 37.000 | 37.000 | 37.000 | Póliza | policy_id |
| claims | 50.000 | 50.000 | 50.000 | Siniestro | claim_id |
| claim_payments | 38.843 | 38.843 | 38.843 | Pago | payment_id |
| **Total** | **192.843** | **192.843** | **192.843** | | |

Los formatos representan las mismas filas. Cada póliza referencia a un titular y un vehículo. Cada siniestro referencia a una póliza y cada pago a un siniestro. Las FK usan el nombre de la PK de destino. En esta versión hay una póliza por vehículo y un pago por siniestro pagado. La unicidad de `policies.vehicle_id` y `claim_payments.claim_id` se observa en los datos y se verifica mediante consultas.

## Esquema esperado y comprobado

Los identificadores técnicos son INTEGER. Las fechas son DATE en el esquema lógico y texto ISO en SQLite. Los campos de texto incluyen los códigos postales. Los importes están en USD y se compararon con Decimal. Todas las columnas son obligatorias.

| Tabla | INTEGER | DATE | NUMERIC | Texto |
|---|---|---|---|---|
| policyholders | policyholder_id | date_of_birth, licensed_since | — | full_name, state, city, zip_code, credit_band |
| vehicles | vehicle_id, model_year | — | (10,2) market_value | vin, make, model, body_type |
| policies | policy_id, policyholder_id, vehicle_id, deductible | start_date, end_date | (10,2) annual_premium | policy_number, coverage, status |
| claims | claim_id, policy_id | loss_date, reported_on | (12,2) claim_amount, reserve_amount, paid_total | claim_number, loss_state, peril, status |
| claim_payments | payment_id, claim_id | paid_on | (12,2) amount | payee, method |

## Reproducción local

Se usó Python 3.13.4 y su biblioteca estándar. Desde la raíz, con la entrega descargada en `data/raw/`, ejecutar `python profile_source.py`. El script permite repetir las verificaciones sin credenciales ni red. Se añadió para cotejar ambos formatos y reproducir los 35 controles. Las huellas fijan la descarga local y el SQL revisado.

Para reconstruir los insumos en una carpeta vacía, descargar el [ZIP v1 de Kaggle](https://www.kaggle.com/api/v1/datasets/download/generaterealdata/synthetic-auto-insurance-claims?datasetVersionNumber=1) como `data/raw/synthetic-auto-insurance-claims.zip`. Verificar el SHA-256 de PROJECT_MEMORY.md y ejecutar `python -m zipfile -e data/raw/synthetic-auto-insurance-claims.zip data/raw`. Guardar [checks.sql](https://raw.githubusercontent.com/generaterealdata/synthetic-datasets/67f648cd463541f24914ef8a02857741cae10c37/auto-insurance-claims/checks.sql) en la misma carpeta, conservando los bytes originales.

El perfil lee SQLite en modo de solo lectura, verifica el ZIP, coteja cada CSV con su tabla ordenada por PK y ejecuta las consultas en una copia en memoria. Un índice temporal sobre `claim_payments.claim_id` acelera la búsqueda de pagos. El informe local `reports/source_profile.json` guarda conteos, tipos, huellas, tamaños y resultados por número de consulta, sin registros ni ejemplos individuales. Git excluye `data/` y los perfiles JSON de `reports/`. El informe de cierre de Bronze se versiona como Markdown.

[Bitácora de validación](PROJECT_MEMORY.md) · [Contexto para coordinación](CHATGPT_PROJECT_CONTEXT.md)
