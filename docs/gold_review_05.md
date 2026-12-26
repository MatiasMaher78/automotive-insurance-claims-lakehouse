# Entregable 05 · Gold y modelado dimensional

**PASS · Gold & Dimensional Modeling.** ChatGPT Web aprobó el Entregable 05 con las evidencias reales de Databricks y la inspección directa de los siete CSV de `12_gold_analytics`. El responsable del proyecto comunicó los resultados y la huella que se consignan en este cierre.

En `automotive_insurance.gold` se validaron **8 tablas Managed Delta y 71.060 filas**. Las tres dimensiones reúnen 3.949 filas y los cinco hechos, 67.111. Las ocho tablas conservaron la versión Delta 0. Se comprobaron los diez roles temporales y las siete sumas financieras. El calendario abarca del 2023-01-01 al 2026-06-30, ambos inclusive.

[Contrato, diagrama y KPI](gold_contract_05.md) · [Modelo](../notebooks/09_gold_model.py) · [Controles](../notebooks/09_gold_controls.py) · [Spark SQL analítico](../notebooks/12_gold_analytics.sql)

## Alcance verificado

Se contrastaron README.md, PROJECT_MEMORY.md, CHATGPT_PROJECT_CONTEXT.md, la validación Bronze y los contratos, consultas y cierres de Silver y Reconciliation. La base local es el commit de cierre financiero en main. El modelo usa las claves de fuente del corte aprobado, conserva las fechas de cada proceso y separa documentos y movimientos. La categoría se integra en el plan. Pólizas sin vehículos o con varios siguen en la cartera.

| Capa | Evidencia disponible | Comprobación E05 |
|---|---|---|
| Bronze | E02 aprobó 10 tablas y 73.434 filas | Lectura local del contrato y los SHA-256 de los CSV preparados |
| Silver | E03 aprobó 10 tablas y 73.434 filas | Contrato, referencias y huella documentada |
| Reconciliation | E04 aprobó 3 tablas y 36.395 filas | Contrato, siete controles, clasificaciones y huella documentada |
| Gold | E05 aprobó 8 tablas y 71.060 filas | Dos pasadas y validación independiente en Databricks. ChatGPT Web cotejó los siete CSV analíticos |

Las huellas E03 y E04 proceden de los cierres aprobados y fijan las fuentes del modelo. La huella E05 corresponde al resultado Gold comunicado al cierre.

```text
E03_FINGERPRINT = 091a01771d3820116a31b75086b0535b173aa88cdeac75a6a5a53f695f1b7bf1
E04_FINGERPRINT = f5ef8ab8020b7971dc7fcb567b11bdee2ff1d4b2208ae926a06302809c80d442
E05_FINGERPRINT = 31a7b0adc8cd8e432a32c6cd87461f8c8ae584985618ebf2bb850f49a69d5395
```

Estas huellas usan nombre de tabla, identidad Delta, filas, versión y última operación con la serialización aprobada de E03. La comprobación local valida la referencia documental. La comprobación de las 13 identidades vivas se realiza dentro de `guard_inputs` al iniciar la construcción, antes de publicar y al terminar cada pasada. Un cambio de identidad, historial, formato, administración o volumen impide continuar. Las entradas deben conservar versión 0.

### Ejecución real en Databricks

| Etapa | Salida confirmada | Resultado |
|---|---|---|
| Primera pasada de `10_gold_ingestion` | `CREATED 8 SKIPPED 0 VALIDATED 0` | Se crearon las tres dimensiones y los cinco hechos |
| Segunda pasada de `10_gold_ingestion` | `CREATED 0 SKIPPED 8 VALIDATED 0` | Se verificaron y omitieron los ocho destinos |
| Idempotencia | `E05_IDEMPOTENCY_OK` | Las ocho versiones se mantuvieron en 0 |
| Validación independiente con `11_gold_validation` | `E05_VALIDATION_OK 8 VALIDATED` | Se verificaron los ocho destinos en modo de lectura |

La salida del control de idempotencia confirma la estabilidad del historial.

```text
E05_IDEMPOTENCY_OK 8 SKIPPED | 0 cambios de versión
```

## Inventario Gold validado

| Tabla | Filas | Clave |
|---|---:|---|
| dim_date | 1.277 | date_key |
| dim_plan | 5 | plan_key |
| dim_policy | 2.667 | policy_key |
| fact_invoices | 33.078 | invoice_id |
| fact_payments | 30.408 | payment_id |
| fact_claims | 650 | claim_id |
| fact_claim_payments | 308 | claim_payment_id |
| fact_commissions | 2.667 | commission_id |
| **Total de las dimensiones** | **3.949** | |
| **Total de los hechos** | **67.111** | |
| **Total físico Gold** | **71.060** | |

Los conteos por tabla del modelo local se corresponden con los totales de dimensiones y hechos confirmados en Databricks. Las 71.060 filas representan el inventario físico. Cada KPI usa su propio grano.

### Conservación financiera

Databricks confirmó la conservación de las siete sumas del cierre E04. El contraste local previo también comparó los importes por clave. La moneda sigue sin confirmar. Cada fila de la matriz representa un concepto financiero independiente.

| Hecho | Campo | Total |
|---|---|---:|
| Factura | amount_due | 4.212.109,90 |
| Cobro | amount_paid | 3.871.644,85 |
| Siniestro | estimated_loss | 1.285.688,50 |
| Siniestro | approved_amount | 549.028,86 |
| Siniestro | deductible | 325.000,00 |
| Liquidación | paid_amount | 339.127,98 |
| Comisión | commission_amount | 33.950,11 |

## Resultados de las siete consultas analíticas

ChatGPT Web inspeccionó directamente los siete CSV exportados de [12_gold_analytics](../notebooks/12_gold_analytics.sql) y recalculó los totales. Coincidieron con la referencia previa. La tabla registra los agregados comunicados para cada salida y su correspondencia con el [diccionario de KPI](gold_contract_05.md#diccionario-de-indicadores). Los CSV quedan fuera del índice Git.

| Consulta | KPI | Grano de la salida | Resultado del corte aprobado |
|---|---|---|---|
| 1 · Cartera | K01 | Corte completo | 2.667 pólizas entre todos los estados |
| 2 · Facturas | K02–K05 | Cohorte de emisión | 33.078 emitidas por 4.212.109,90. 30.408 con cobro completo y 2.670 sin pago asociado. Tasa por cantidad de 91,9282 % |
| 3 · Emisión y cobro | K06–K07 | 42 meses de calendario | 33.078 facturas por 4.212.109,90 según fecha de emisión y 30.408 cobros por 3.871.644,85 según fecha efectiva de cobro |
| 4 · Siniestros | K08–K12 | Mes de denuncia y estado observado al corte | 650 reportados, 463 aprobados, 113 denegados y 74 en revisión. De los aprobados, 155 carecen de pago asociado |
| 5 · Liquidaciones | K13 | Mes de liquidación | 308 movimientos por 339.127,98. Se incluyen 121 de importe cero |
| 6 · Comisiones | K14 | Mes de registro y estado | 2.457 pagadas por 31.250,28 y 210 pendientes por 2.699,83. Total de 2.667 por 33.950,11 |
| 7 · Actividad por plan | K15 | Una fila por plan | Los cinco planes recomponen 2.667 pólizas, 33.078 facturas, 30.408 cobros, 650 siniestros, 308 liquidaciones y 2.667 comisiones. Los importes agregados coinciden con los totales globales |

### Comprobaciones de cobertura y cálculo

Las siete celdas cubren los **15 KPI** de K01 a K15. Se cotejaron los filtros, los roles de fecha, las medidas y el nivel de agrupación del SQL con el diccionario. La consulta por plan agrega cada proceso antes de unir los resultados. La tasa global se recalcula con los conteos acumulados.

- **Cobro completo por cantidad.** 30.408 + 2.670 = 33.078. El cociente 100 × 30.408 / 33.078 da 91,9282 % a cuatro decimales. Una factura sin cobro asociado requiere información de vencimiento y fecha de corte para determinar mora.
- **Siniestros y movimientos.** 463 + 113 + 74 = 650. Los 155 aprobados sin movimiento incluyen 47 con aprobación cero según E04. Los otros 308 aprobados tienen liquidación coincidente. Los 121 movimientos por cero cuentan en K13 y quedan fuera de K12.
- **Comisiones.** 2.457 + 210 = 2.667 y 31.250,28 + 2.699,83 = 33.950,11. El estado corresponde al corte. La falta de identificadores impide evaluar la identidad del agente en las 2.667 comisiones.

## Evidencia local del informe previo

El informe previo registró 22 pruebas específicas de E05 incluidas en las 62 de la suite completa. El cierre documental conserva esos resultados. Los siguientes comandos identifican el procedimiento local original.

```powershell
python -B -m unittest discover -s tests -p test_gold.py
python -B -m unittest discover -s tests -p "test_*.py"
python -B tests/check_gold_snapshot.py
```

| Ejercicio | Evidencia local | Alcance |
|---|---|---|
| [Pruebas específicas](../tests/test_gold.py) | 22 aprobadas, incluidas en la suite | 14 pruebas de modelo y 8 de publicación. SQLite, fixtures sintéticas, planificación real y dobles del catálogo |
| Suite de regresión | 62 aprobadas en total | Incluye los controles anteriores. Las operaciones sobre Spark y Delta están simuladas |
| [Contraste del corte](../tests/check_gold_snapshot.py) | 10 archivos, 8 proyecciones, 7 conceptos financieros y 7 consultas | Verifica SHA-256, cabeceras y filas de los CSV locales. Ejecuta las expresiones relacionales sobre SQLite y contrasta grano, calendario, fechas, sumas y resultados por periodo y plan |

El contraste requiere los archivos preparados originales y `reports/insurance_v2_100k.json` en sus rutas locales. Reconstruye en memoria las columnas necesarias con el adaptador SQL de E04. Trabaja con importes enteros de escala dos. La salida detallada imprime centésimas para los KPI y unidades decimales para las sumas de control. Se reemplaza la expansión de la serie de fechas por una lista de días y se registra la aritmética de fechas equivalente. Los SELECT analíticos se ejecutan retirando el catálogo. La evidencia sobre la persistencia Delta corresponde a las ejecuciones reales documentadas al comienzo del informe.

Entre los casos de regresión hay un día bisiesto, roles intercambiados dentro de un calendario válido, movimientos duplicados o faltantes, póliza con plan incorrecto, dos cobros en un mes posterior a la emisión, importes intercambiados con total idéntico, un movimiento en cero, un plan sin emisiones, un agente no evaluable y una colisión durante CTAS. También se ensayan recuperación parcial, lectura incompleta, conflicto en el último destino y sustitución de una fuente.

## Controles de publicación

1. El [setup](../notebooks/09_gold_setup.sql) crea el esquema de forma idempotente. Las definiciones compartidas contienen las proyecciones y el contrato de determinismo.
2. El control de fuentes reconstruye ambas huellas antes de derivar los extremos del calendario. Se verifican las ocho proyecciones, columnas obligatorias, PK, filas y coincidencia de claves en ambas direcciones. Cada rol se compara contra el documento original además de comprobar su pertenencia al calendario.
3. Los controles validan póliza y plan, cadenas de documentos, conteos de pagos por cabecera, siete totales decimales e indicadores de E04. Los saldos y movimientos se revisan por separado.
4. Se inspeccionan todos los destinos presentes antes de la primera escritura. Se exige Managed Delta, versión 0, operación `CREATE TABLE AS SELECT`, esquema ordenado, contenido y multiplicidad idénticos mediante `exceptAll` bidireccional, incluidos metadatos. Una desviación detiene la pasada.
5. Para cada destino ausente, una vista temporal con nombre único alimenta `CREATE TABLE … USING DELTA AS SELECT`. Se elimina únicamente la vista en `finally`. Si aparece una tabla entre la inspección y el CTAS, la creación exclusiva falla. La nueva tabla se vuelve a leer y comparar.
6. La segunda pasada exige ocho omisiones y estados idénticos. La validación independiente reconstruye los resultados esperados y falla si falta algún destino. La huella de salida incluye identidades, versiones, operaciones y conteos.

La unidad de atomicidad es cada tabla Delta. Ejecutar con un único escritor y orígenes estables. Si se interrumpe una publicación, conservar los objetos existentes y revisar las fuentes. Al reanudar, la ingesta acepta únicamente los destinos equivalentes y crea los faltantes. Si se detecta divergencia, registrar el objeto, su versión y el error para revisión. Habilitar el consumo tras la validación completa.

## Procedimiento de reproducción en Databricks

1. Utilizar el mismo catálogo y workspace del cierre E04, con Serverless y permisos para leer Silver y Reconciliation, consultar el historial y crear el esquema y las tablas Gold. El esquema validado es `automotive_insurance.gold`.
2. Importar los seis archivos de notebooks de E05 en formato fuente y conservar los nombres relativos sin extensión en el workspace. Los cuatro Python y las dos piezas SQL deben quedar al lado de `00_bronze_contract`, `03_silver_contract` y `03_silver_quality`. Esas tres dependencias se cargan mediante `%run` para reutilizar definiciones. Los archivos compartidos `09_gold_model` y `09_gold_controls` se cargan automáticamente.
3. Ejecutar `09_gold_setup.sql`. Verificar el esquema. Ejecutar [10_gold_ingestion](../notebooks/10_gold_ingestion.py) con Run All. Guardar las salidas de ambas pasadas, incluidas las dos huellas de entrada, filas, sumas, versiones, operaciones y la huella de salida.
4. Abrir [11_gold_validation](../notebooks/11_gold_validation.py) en una sesión independiente y ejecutar Run All. Comparar la huella y los ocho estados con ambas pasadas.
5. Ejecutar las siete celdas de [12_gold_analytics](../notebooks/12_gold_analytics.sql) en orden. Contrastar los agregados con K01–K15, incluidos los 42 meses de facturación y cobro y los cinco planes. Conservar salidas agregadas, evitando URLs privadas, IDs del workspace y credenciales.

El criterio para una reproducción sobre el mismo corte es conservar las ocho identidades y versiones, las siete sumas y los totales de las siete consultas. En un entorno nuevo, la identidad física de cada tabla depende de su creación.

## Competencias profesionales demostradas

- Modelado de procesos financieros con definiciones verificables de documento, movimiento y estado al corte.
- Traducción de criterios de negocio a controles de aceptación y separación entre evidencia local y remota.
- Gestión de incidentes de publicación parcial y decisiones de alcance ante moneda, temporalidad e identidad incompletas.

## Skills técnicas demostradas

- Modelado dimensional, claves conformadas, calendario con roles y análisis de aditividad.
- Spark SQL con CTE, agregación previa por proceso, divisiones protegidas y aritmética decimal.
- PySpark, Spark Connect, Unity Catalog, Managed Delta, CTAS exclusivo, controles de historial y linaje por huellas.
- Python, unittest, SQLite en memoria, comparación por multiconjuntos y regresión sobre totales y claves.
