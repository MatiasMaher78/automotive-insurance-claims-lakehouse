# Automotive Insurance Claims Lakehouse

**Ingeniería de datos para seguros de vehículos** · Python, PySpark, Spark SQL y Databricks

**[Databricks · 31 tablas Delta](docs/orchestration_review_06.md)  ·  [15 KPI en Spark SQL](notebooks/12_gold_analytics.sql)  ·  [119 pruebas en GitHub Actions](docs/testing_review_07.md)**

**¿Qué siniestros aprobados requieren una revisión de pagos?** De los 463 siniestros aprobados, 155 carecen de movimiento. Al cruzar la evaluación con los pagos, la lista para revisar se reduce a **108 con importe positivo**, por un total de **209.900,88** en unidades de origen. Los otros 47 tienen una aprobación por cero. [Ver la consulta que identifica los tres grupos](docs/architecture_08.md#siniestros-para-revisar).

El proyecto transforma datos sintéticos de seguros en indicadores de facturación, cobros, siniestros y comisiones. Los contratos y las consultas permiten verificar cómo se calcula cada importe. La moneda y la fecha efectiva de desembolso de las comisiones se desconocen.

[Modelo dimensional](docs/architecture_08.md) · [Diccionario de KPI](docs/gold_contract_05.md) · [Evidencia en Databricks](docs/orchestration_review_06.md) · [Pruebas y CI](docs/testing_review_07.md)

## Resultados del análisis

| Pregunta | Respuesta en la instantánea | Evidencia |
|---|---|---|
| ¿Qué proporción de facturas se cobró por completo? | **91,9282 %** por cantidad. Se cobraron en su totalidad 30.408 de 33.078 facturas emitidas. Otras 2.670 carecen de cobro asociado. | [Facturación y cobro](notebooks/12_gold_analytics.sql) |
| ¿Qué ocurrió con los siniestros reportados? | **650 reportados**. Hubo 463 aprobaciones, 113 denegaciones y 74 casos en revisión. Entre los 308 pagos registrados hubo 121 por importe cero. | [Reglas por siniestro](docs/financial_contract_04.md) |
| ¿Cuánto figura pendiente en comisiones? | **210 comisiones por 2.699,83** sobre 2.667 registros. Las restantes 2.457 figuran pagadas por 31.250,28. | [Resultados de las siete consultas](docs/gold_review_05.md) |

Las cifras describen una cartera sintética de **2.667 pólizas**. El conjunto incluye 171 del plan Motorcycle dentro de la categoría Auto. Para evaluar mora hace falta contrastar el vencimiento con una fecha de corte y una regla de negocio. La evidencia disponible permite comparar movimientos con documentos y analizar su estado al corte.

## Arquitectura Medallion

El modelo conserva los documentos conciliados y los movimientos de caja en tablas de hechos separadas. Gold usa dos entradas porque necesita tanto el estado de cada documento como el detalle original de cada cobro o liquidación.

```mermaid
flowchart LR
    accTitle: Arquitectura Medallion del corte Auto
    accDescr: Diez CSV entran en Bronze y pasan a Silver. Gold combina documentos conciliados y movimientos de Silver. Siete consultas generan quince indicadores.
    src["CSV en Volume<br/>10 archivos"]
    bronze["Bronze<br/>73.434 filas"]
    silver["Silver<br/>73.434 filas"]
    rec["Reconciliation<br/>36.395 documentos"]
    gold["Gold<br/>3 dimensiones<br/>5 hechos"]
    sql["Spark SQL<br/>15 KPI"]
    src --> bronze --> silver
    silver --> rec
    rec -->|Documentos| gold
    silver -->|Movimientos y catálogos| gold
    gold --> sql
    classDef input fill:#F2F5FA,stroke:#5A708E,color:#172D49
    classDef raw fill:#FCE9D8,stroke:#AB5626,color:#632C0F
    classDef typed fill:#E2EBF4,stroke:#517195,color:#1B3858
    classDef audit fill:#D9F2EF,stroke:#09746B,color:#084740
    classDef mart fill:#FFF0BC,stroke:#AC7511,color:#593B00
    classDef result fill:#193754,stroke:#193754,color:#FFFFFF
    class src input
    class bronze raw
    class silver typed
    class rec audit
    class gold mart
    class sql result
```

| Capa | Tablas | Filas | Control de paso |
|---|---:|---:|---|
| [Bronze](reports/bronze_validation_02.md) | 10 | 73.434 | SHA-256 de los diez CSV, clave primaria y equivalencia CSV–Delta |
| [Silver](docs/silver_review_03.md) | 10 | 73.434 | Tipos, precisión y diez relaciones. Los 60 controles críticos reportaron cero incumplimientos |
| [Reconciliation](docs/financial_review_04.md) | 3 | 36.395 | Una fila por factura, siniestro o comisión. Siete sumas financieras conservadas |
| [Gold](docs/gold_review_05.md) | 8 | 71.060 | Tres dimensiones, cinco hechos y diez roles de fecha. Validación independiente en lectura |

El inventario comprobó **31 tablas Managed Delta y 254.323 filas físicas** en Unity Catalog. Una póliza puede aparecer en varias capas. El volumen físico sirve para auditar la publicación. La cartera se mide en `dim_policy`.

### Decisiones de modelado

- **Conservar el grano.** Una factura puede tener varios cobros. Se agregan por factura antes de conciliar y se conservan los movimientos para analizar cuándo entró el dinero.
- **Respetar la fecha del evento.** El calendario compartido tiene 1.277 días. Facturación usa la emisión. Cobranza usa la fecha del movimiento. Los reportes de siniestros y sus pagos también usan fechas distintas.
- **Evitar atribuciones falsas.** Hay 863 pólizas sin vehículo relacionado y 825 con varios. El siniestro identifica la póliza. Atribuirlo a cada vehículo podría perder casos o duplicar importes.

[Grano, claves y procedencia](docs/architecture_08.md) · [Modelo PySpark](notebooks/09_gold_model.py) · [Consultas Spark SQL](notebooks/12_gold_analytics.sql)

## Orquestación y recuperación

El Job principal se ejecuta bajo demanda en Databricks Serverless. Las cinco tareas terminaron en **18 min 57 s**. El cotejo de sus salidas confirmó las cuatro huellas aprobadas. Las 31 tablas conservaron la versión Delta 0. El segundo diagrama incluye un Job aislado para ensayar la recuperación ante un fallo controlado.

```mermaid
flowchart LR
    accTitle: Orquestación de los dos Jobs de Lakeflow
    accDescr: Cinco tareas principales secuenciales y tres tareas en un laboratorio independiente. La reparación abarcó únicamente la segunda y la tercera del laboratorio.
    subgraph principal["Principal · 18 min 57 s"]
        direction LR
        A["01 · Bronze"] --> B["04 · Silver"] --> C["07 · Conciliación"] --> D["10 · Gold"] --> E["11 · Validación"]
    end
    subgraph lab["Repair run"]
        direction LR
        S["start"] --> F["controlled_failure"] --> V["downstream_validation"]
    end
    classDef ready fill:#D9F2EF,stroke:#09746B,color:#084740
    classDef inspected fill:#193754,stroke:#193754,color:#FFFFFF
    classDef repaired fill:#FFF0BC,stroke:#AC7511,color:#593B00,stroke-width:2px
    class A,B,C,D ready
    class S,E inspected
    class F,V repaired
```

Las flechas representan dependencias de éxito. En el ensayo intencional falló `controlled_failure` y quedó bloqueada `downstream_validation`. Con `inject_failure=false`, **Repair run** completó ambas sin repetir `start`. El ensayo registró cero filas escritas y un retry automático adicional cuya causa sigue sin determinar.

[Job principal](jobs/automotive_insurance_lakehouse.json) · [Ensayo de recuperación](jobs/automotive_insurance_recovery_lab.json) · [Procedimiento y evidencias](docs/orchestration_runbook_06.md)

## Probar el proyecto en local

La suite portable se ejecuta desde la raíz con Git y Python 3.13.4. Los casos usan datos sintéticos en memoria y dobles de Spark. La primera instalación descarga las dependencias con versión y hash fijados. Las 119 pruebas se pueden ejecutar sin los CSV del proyecto ni una cuenta de Databricks.

```powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -I -B -X utf8 tools/check_repository.py
& $py -m pip install --require-hashes --only-binary=:all: -r requirements-test.txt
& $py -m pip check
& $py -B -X utf8 -m pytest -q -ra
```

**CI verificada en GitHub Actions.** Para `332b019`, el Job `checks` aprobó las 119 pruebas en **0,92 s** de pytest sobre Ubuntu 24.04. El control del repositorio inspeccionó 53 archivos con cero alertas. La ejecución independiente de Silver con el manifiesto y los diez CSV se documenta aparte.

[Workflow](.github/workflows/ci.yml) · [Reproducción en Windows y Linux](docs/testing_review_07.md) · [Casos de prueba](tests/) · [Preparación del corte](prepare_auto.py)

## Competencias profesionales

- **Definición de métricas.** Traducir una consulta de negocio en reglas que distinguen ausencia de movimiento, importe cero y pago completo.
- **Conciliación y trazabilidad.** Justificar cada importe con su fuente, documentar excepciones y delimitar qué conclusiones permite la evidencia.
- **Operación y recuperación.** Establecer criterios para frenar una publicación, localizar el primer fallo y recuperar las tareas afectadas.

## Skills técnicas

| Área | Implementación |
|---|---|
| Ingeniería de datos | Python, PySpark, Spark Connect, Unity Catalog, Delta Lake y CTAS exclusivo |
| Modelado y SQL | Esquema dimensional, claves estables, roles temporales, CTE, ventanas y aritmética decimal |
| Orquestación | Lakeflow Jobs, DAG secuencial, parámetros, políticas de retry y Repair run |
| Calidad y CI | Pytest, unittest, SQLite, SQLGlot, validación de JSON, GitHub Actions y SHA-256 |

## Datos, licencia y alcance

La fuente vigente es [Insurance Sample Database](https://databasesample.com/datasets/insurance-sample-database), v2, edición 100K, con datos sintéticos [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). El corte Auto selecciona diez tablas y descarta datos de contacto, matrículas, VIN y texto libre. Los datos originales, las salidas por fila y los registros privados de ejecución se conservan fuera del repositorio.

El análisis cubre una instantánea. Para determinar rentabilidad, reservas o siniestralidad actuarial se necesitarían otras bases y reglas. El workflow automatiza las comprobaciones de código. La actualización de Databricks requiere autorización manual.

Copyright © 2026 Matías Maher. El código, los diagramas y la documentación propios se distribuyen bajo la [licencia MIT](LICENSE). Las fuentes externas conservan sus licencias y atribuciones. La fuente histórica de E00 se acredita a [GenerateRealData](https://www.kaggle.com/datasets/generaterealdata/synthetic-auto-insurance-claims) bajo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

[Fuentes y revisión de publicación](docs/publication_review_08.md) · [Modelo y límites de medición](docs/architecture_08.md) · [Índice de evidencias](docs/portfolio_review_08.md)
