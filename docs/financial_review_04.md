# Entregable 04 · Conciliación financiera

**PASS · Entregable 04 cerrado.** ChatGPT Web aprobó las evidencias de ejecución real en Databricks comunicadas por el responsable del proyecto. La segunda pasada reutilizó las tres tablas sin escribir nuevas versiones. La validación posterior reprodujo las tres conciliaciones en modo de lectura. Las siete sumas de control coinciden con las referencias locales.

[Resultados remotos](#ejecucion-remota) · [Contrato y matriz de reglas](financial_contract_04.md) · [Consultas Spark SQL](../notebooks/06_reconciliation_queries.py) · [Controles PySpark](../notebooks/06_reconciliation_controls.py) · [Pruebas locales](../tests/test_reconciliation.py)

## Ejecución remota

**Fuente de evidencia.** Resultados de Databricks aportados por el responsable y aprobados por ChatGPT Web. La etapa de cierre consistió en documentar y cotejar esos resultados con el código evaluado y la referencia local. Los resúmenes de esta sección corresponden al workspace. La sección 3 recoge el contraste sobre los CSV preparados y la sección 5 documenta los ensayos simulados.

El esquema `automotive_insurance.reconciliation` quedó operativo con tres tablas Delta administradas. Se verificaron diez relaciones de origen con cero referencias huérfanas. Los controles financieros y temporales reportaron cero advertencias.

| Tabla | Grano y clave lógica | Filas | Versión Delta | Última operación |
|---|---|---:|---:|---|
| `invoice_reconciliation` | Factura · `invoice_id` | 33.078 | 0 | `CREATE TABLE AS SELECT` |
| `claim_reconciliation` | Siniestro · `claim_id` | 650 | 0 | `CREATE TABLE AS SELECT` |
| `commission_reconciliation` | Comisión · `commission_id` | 2.667 | 0 | `CREATE TABLE AS SELECT` |
| **Total de filas** | **Tres granos distintos** | **36.395** | | |

### Publicación, idempotencia y validación

Salidas comunicadas para las dos pasadas de [07](../notebooks/07_reconciliation_ingestion.py) y la comprobación independiente de [08](../notebooks/08_reconciliation_validation.py), en ese orden.

```text
CREATED 3 SKIPPED 0 VALIDATED 0

CREATED 0 SKIPPED 3 VALIDATED 0
E04_IDEMPOTENCY_OK 3 SKIPPED | 0 cambios de versión

CREATED 0 SKIPPED 0 VALIDATED 3
E04_VALIDATION_OK 3 VALIDATED
```

Las huellas de origen y destino permanecieron estables en las tres ejecuciones. La de Silver coincide con el [cierre de E03](silver_review_03.md). La de conciliación resume identidad, filas, versión y operación por tabla. La equivalencia de contenido se comprueba por separado en ambas direcciones, incluyendo la multiplicidad.

```text
E03_FINGERPRINT = 091a01771d3820116a31b75086b0535b173aa88cdeac75a6a5a53f695f1b7bf1
E04_FINGERPRINT = f5ef8ab8020b7971dc7fcb567b11bdee2ff1d4b2208ae926a06302809c80d442
```

### Clasificaciones observadas en Databricks

| Dominio | Estado de origen | Resultado calculado | Filas |
|---|---|---|---:|
| Facturas | Emitida | `FULL` | 30.408 |
| Facturas | Emitida | `NO_PAYMENT` | 2.670 |
| Siniestros | Aprobado | `APPROVED_WITHOUT_PAYMENT` | 155 |
| Siniestros | Aprobado | `MATCHED` | 308 |
| Siniestros | `denied` | `NO_APPROVAL` | 113 |
| Siniestros | `under review` | `NO_APPROVAL` | 74 |
| Comisiones | `paid` | `link_state = MATCHED` y `amount_state = MATCHED` | 2.457 |
| Comisiones | `pending` | `link_state = MATCHED` y `amount_state = MATCHED` | 210 |

El conteo de movimientos permite distinguir los 155 aprobados sin pago de los 308 con pago coincidente. Entre los primeros, 47 tenían valor aprobado cero. Entre los segundos, 121 tenían un movimiento por importe cero. La ausencia de movimiento no determina mora. En las 308 comparaciones se utilizó directamente el aprobado, sin deducir nuevamente la franquicia.

### Qué cuenta `COMMISSION_SCALE_CHANGED`

El [SQL de comisiones](../notebooks/06_reconciliation_queries.py) calcula el importe teórico como `payment_base × rate / 100` con aritmética decimal. La base procede de `payments.amount_paid` y la tasa de `commissions.rate`. Para un enlace `MATCHED` conserva `unrounded_amount` como `DECIMAL(33,6)` y obtiene `expected_amount` mediante `CAST(round(raw_calculation, 2) AS DECIMAL(28,2))`. El [control PySpark](../notebooks/06_reconciliation_controls.py) cuenta las filas que satisfacen esta condición:

```python
F.col("unrounded_amount") != F.col("expected_amount")
```

**En 1.694 comisiones cambió el valor numérico al redondear a dos decimales.** La comparación ignora los ceros de representación. Por ejemplo, `3.500000` y `3.50` son iguales, mientras que `3.505000` se convierte en `3.51` y sí incrementa el indicador. Si la comparación produce NULL, el filtro no incluye la fila. La métrica cuenta comisiones una sola vez por su clave, tanto pagadas como pendientes.

El control de discrepancia compara `commission_amount` con `expected_amount`. Las 2.667 comisiones tuvieron un enlace y un importe coincidentes. Por tanto, los 1.694 cambios de redondeo son informativos. Los empates y el contraste con redondeo al par de la sección 1 proceden del perfil local.

### Indicadores comunicados

| Indicador remoto | Filas | Interpretación |
|---|---:|---|
| `APPROVED_ZERO_NO_PAYMENT` | 47 | Aprobado por cero sin registro de pago |
| `ZERO_PAID_WITH_MOVEMENT` | 121 | Pago registrado por importe cero |
| `COMMISSION_SCALE_CHANGED` | 1.694 | Diferencia entre el cálculo previo al redondeo y el esperado a dos decimales |
| `AGENT_NOT_EVALUABLE` | 2.667 | Identidad del agente ausente en la proyección |
| `SPLIT_RECEIPTS` | 0 | Facturas con más de un cobro |
| `SPLIT_SETTLEMENTS` | 0 | Siniestros con más de una indemnización registrada |
| `SHARED_BASE_ROWS` | 0 | Comisiones cuya base se comparte con otra |

Los indicadores describen subconjuntos y pueden superponerse. Las siete sumas conciliadas se registran en la [tabla comparativa](#sumas-de-control-por-concepto). Se mantienen `currency_status = UNSPECIFIED` y `agent_check = NOT_EVALUABLE`. La evidencia alcanza a la trazabilidad póliza–factura–cobro y al importe registrado de la comisión. Falta evidencia para identificar al agente, confirmar su tarifa contractual o acreditar un desembolso efectivo.

## 1. Hallazgos que afectan la interpretación

- **Presencia de movimientos.** Hay 155 siniestros aprobados sin pago. En 47 el aprobado es cero y en 108 es positivo. Además, 121 siniestros sí tienen un registro de pago por importe cero. El control distingue estos casos por el número de filas. El monto por sí solo confundiría casos distintos.
- **Base de comisión.** El [SQL de validación del proveedor](https://databasesample.com/datasets/insurance-sample-database) compara la comisión con el porcentaje del pago vinculado y redondea el resultado individual a dos decimales. La selección local contiene 2.667 comisiones que cumplen esa fórmula. Hay 424 empates de media centésima y cambiar a redondeo al par alteraría 221 resultados. Se conserva el producto sin redondear y el valor esperado a escala dos.
- **Franquicia.** La regla SQL detallada compara el pago con el importe aprobado. La documentación narrativa podría llevar a deducir la franquicia otra vez. El [registro de E01](../PROJECT_MEMORY.md) documenta 308 discrepancias al repetir el descuento. Las 308 comparaciones directas coinciden también en la referencia local de este entregable.
- **Unidad monetaria.** La página consultada, las cabeceras y el [contrato Silver](silver_contract_03.md) carecen de código de moneda. Las cifras del informe están en unidades nominales. Se evita relacionar esas cifras con la moneda del conjunto de datos histórico de E00.

## 2. Preflight y evidencia de origen

Se revisaron README.md, PROJECT_MEMORY.md, CHATGPT_PROJECT_CONTEXT.md, el cierre Bronze, los documentos de contrato y validación Silver, los notebooks compartidos, `prepare_auto.py` y el manifiesto de E01. La rama `main` partía del commit Silver `0fccff0`. La lectura de los diez archivos preparados comprobó sus SHA-256 antes de analizar las relaciones financieras. Los CSV son un contraste local de las columnas de negocio. La fuente de los notebooks es Silver de solo lectura.

| Evidencia | Uso en esta entrega |
|---|---|
| [Bronze E02](../reports/bronze_validation_02.md) | Procedencia documental. La huella se contrasta con el contrato compartido al revisar los archivos |
| [Silver E03](silver_review_03.md) | Origen de ejecución. Los diez estados de Delta, con identidad, filas, versión y operación, deben reproducir la huella de aprobación |
| [Perfil financiero local](../tests/check_financial_snapshot.py) | Lectura de los CSV de E01 con biblioteca estándar. Recalcula cardinalidades, conservación, clasificaciones y sensibilidad del redondeo |
| Databricks E04 | Dos pasadas del notebook 07 y validación independiente de 08 | PASS remoto comunicado por el responsable |

La huella de Bronze se conserva como antecedente documental. La de Silver figura en la evidencia de ejecución remota.

```text
E02_FINGERPRINT = 0585838822ce5f8237aa742cfc725db895b02dc5f338636bcb84fb3b84174b22
```

Se exige la identidad de Silver antes de procesar, antes de crear tablas y al terminar cada pasada. Se reutiliza el algoritmo de `snapshot_hash`, los conteos por tabla, el esquema y los controles de diez referencias. Se exige `MANAGED`, `delta`, unicidad de PK, ausencia de campos de negocio nulos y exactamente una evaluación por siniestro. La referencia E02 documenta el linaje. El pipeline lee exclusivamente Silver y los destinos de conciliación. Los tres notebooks fuente de entregas anteriores se incluyen para reutilizar sus definiciones. Su código de ingesta queda fuera de esta ejecución.

Una alteración de la identidad, versión, operación o cantidad aprobada bloquea la publicación. Los controles se hacen sobre el estado actual y protegen un lote con un escritor y origen estable. Se debe suspender el mantenimiento concurrente. Ante cambios, detenerse y volver a revisar la instantánea con su responsable.

## 3. Referencia local sobre los archivos de E01

Se inspeccionaron las claves y fechas de la selección aprobada. Los rangos siguientes describen fechas presentes en esos datos. El corte contable y la fecha exacta de extracción no están definidos.

| Tabla | Filas | Fechas observadas (mínima a máxima) |
|---|---:|---|
| `policies` | 2.667 | `start_date` 2023-01-01 a 2025-06-30 · `end_date` 2024-01-01 a 2026-06-30 |
| `invoices` | 33.078 | `issue_date` 2023-01-03 a 2025-12-31 · `due_date` 2023-02-02 a 2026-01-30 |
| `payments` | 30.408 | `date` 2023-01-06 a 2026-01-30 |
| `claims` | 650 | `incident_date` 2023-01-10 a 2025-12-31 · `report_date` 2023-02-07 a 2026-01-30 |
| `claim_assessments` | 650 | `date` 2023-02-14 a 2026-02-10 |
| `claim_payments` | 308 | `date` 2023-03-13 a 2026-03-10 |
| `commissions` | 2.667 | `date` 2023-02-04 a 2026-02-27 |

### Facturas y cobros

De 33.078 facturas, 30.408 tienen exactamente un pago por el importe completo y 2.670 carecen de cobro vinculado. El estado de origen es `issued` en las 33.078. La proyección deja intacto ese estado. La distribución local dio `FULL` y `NO_PAYMENT`. Los casos parciales y excedentes se prueban con fixtures. Las fechas observadas cumplen el plazo de treinta días. El importe total de 340.465,05 sin contrapartida de cobro pertenece a las facturas sin pago. El cálculo representa una diferencia de la instantánea. Calificar la mora requiere una fecha de corte y reglas de exigibilidad.

### Siniestros

La selección contiene 650 siniestros, 650 evaluaciones y 308 indemnizaciones. La comprobación local confirmó una evaluación por siniestro y hasta un registro de pago por siniestro. Los 342 siniestros sin movimiento incluyen 155 aprobados, 113 denegados y 74 en revisión.

| Estado de origen | Pagos observados | Casos | Resultado que debe preservarse |
|---|---|---:|---|
| Aprobado | Presente, importe igual al aprobado | 308 | 121 pagos registrados por cero y 187 positivos |
| Aprobado | Ausente | 155 | 47 con aprobado cero y 108 con aprobado positivo |
| Denegado | Ausente | 113 | Sin obligación inferida |
| En revisión | Ausente | 74 | Evaluación pendiente |

La diferencia entre aprobado y pago fue cero en los 308 casos comparables. En los 155 aprobados sin movimiento, el campo `approval_difference` se conserva en NULL. El total de los aprobados sin pago asociado es 209.900,88 unidades de origen. Esa cifra describe el subconjunto y por sí sola no determina mora, fraude, error, pasivo vencido o reserva técnica.

### Comisiones

Hay 2.667 comisiones para 2.667 cobros distintos. Otros 27.741 cobros no tienen una comisión asociada. No se replica el cobro sobre todas las comisiones de una póliza. La base enlazada en la muestra suma 340.922,95 y se usó solo para el diagnóstico local de cardinalidad uno a uno. Las tasas enteras observadas van de 5 a 15. Se confirmaron los 2.667 enlaces entre póliza y factura del pago y el importe de las 2.667 comisiones, con cero discrepancias tras el redondeo documentado. En 1.694 casos el redondeo cambia el importe teórico. Hay 2.457 comisiones `paid` por 31.250,28 y 210 `pending` por 2.699,83. Ambas categorías participan en el control del importe registrado.

Ninguna fila puede validar la identidad del vendedor, porque E01 excluyó el agente. La categoría `agent_check = NOT_EVALUABLE` se conserva en las 2.667. Una coincidencia del importe acredita únicamente la fórmula documentada sobre el cobro asociado. Falta una fuente independiente de liquidación al agente y la confirmación de la moneda.

### Sumas de control por concepto

Los siete controles son independientes. Databricks contrastó cada suma del resultado con su origen Silver mediante `CONSERVED`. La columna local procede del control independiente de los archivos de E01. Las cantidades están en unidades nominales de origen y usan escala dos. Los importes del cuadro no se suman entre sí.

| Dominio | Campo Silver | Campo en conciliación | Importe local exacto |
|---|---|---|---:|
| `invoice_reconciliation` | `invoices.amount_due` | `amount_due` | 4.212.109,90 | 4.212.109,90 | 0,00 |
| `invoice_reconciliation` | `payments.amount_paid` | `collected_amount` | 3.871.644,85 | 3.871.644,85 | 0,00 |
| `claim_reconciliation` | `claims.estimated_loss` | `estimated_loss` | 1.285.688,50 | 1.285.688,50 | 0,00 |
| `claim_reconciliation` | `claim_assessments.approved` | `approved_amount` | 549.028,86 | 549.028,86 | 0,00 |
| `claim_reconciliation` | `claim_assessments.deductible` | `deductible` | 325.000,00 | 325.000,00 | 0,00 |
| `claim_reconciliation` | `claim_payments.amount` | `paid_amount` | 339.127,98 | 339.127,98 | 0,00 |
| `commission_reconciliation` | `commissions.amount` | `commission_amount` | 33.950,11 | 33.950,11 | 0,00 |

La simulación local comparó las claves de cabecera completas y sus cantidades con las salidas de las tres consultas, conservó los 30.408 y 308 movimientos de cada familia y reprodujo las siete sumas a escala dos. Se observaron cero alertas de cronología, estado de decisión, vigencia del plazo facturado y prima en los indicadores programados. El contraste local produjo 36.395 filas entre los tres granos. La ejecución remota confirmó el mismo recuento. El total de cabeceras es un control técnico. Las bases de cálculo no son aditivas entre dominios.

## 4. Publicación y límites transaccionales

El [setup](../notebooks/06_reconciliation_setup.sql) prepara únicamente `automotive_insurance.reconciliation`. La publicación usa una lista cerrada de tres tablas. Las tres consultas completas se validan antes del primer CTAS. Para cada resultado, `exceptAll` en ambos sentidos compara sus claves contra las de la cabecera, con multiplicidad. Se controlan tipos decimales, filas de movimientos y las sumas a grano de fuente. Discrepancias contables visibles en una fila deben conservarse. Un importe alterado por el propio proceso, un cambio de snapshot o una violación de cardinalidad técnica bloquean el lote.

Antes de escribir se comprueban todos los destinos existentes: tabla administrada Delta, proveedor, esquema ordenado y contenido recalculado desde Silver. Se verifica la diferencia de multiconjuntos en ambos sentidos, incluidas las tres columnas de evidencia. Las equivalentes se omiten. Las incompatibles detienen todo el preflight. Se crean exclusivamente destinos ausentes mediante una vista local de sesión con nombre único y `CREATE TABLE … USING DELTA AS SELECT`. La vista se libera en `finally`. Cada creación se relee y valida. Una carrera por el mismo destino produce un conflicto de creación visible.

Cada CTAS tiene su propia confirmación. Si hay un corte, puede quedar una publicación parcial. Guardar las acciones impresas, comprobar que no haya otros escritores y diagnosticar con 08. El modo de lectura falla si falta alguna tabla e informa cuáles. Al solucionar la causa, 07 vuelve a comprobar todo y solo crea las ausentes. Un contenido incompatible o un cambio de fuente requiere decisión manual. La entrega se consume únicamente con las tres tablas validadas y la misma huella en las tres lecturas.

La huella `E04_FINGERPRINT` resume por tabla la identidad Delta, el conteo, la versión y la operación. Se omiten IDs reales en los mensajes. Las tres tablas conservan `_silver_fingerprint` y `_ruleset` para rastrear la fuente y la versión de las reglas. La evidencia de control se conserva como salidas del notebook, junto con los resultados tabulares. Una modificación de la política financiera requiere nueva revisión y gestión explícita de los destinos previos.

## 5. Pruebas y limitaciones locales

Ejecutar en la raíz del proyecto con Python estándar:

```powershell
python -B -m unittest discover -s tests -p test_reconciliation.py -v
python -B tests/check_financial_snapshot.py
```

**20 de 20 pruebas locales aprobadas.** Se repitió la suite durante el cierre. Los resultados de esta sección corresponden a Python local. Trece escenarios financieros usan entradas sintéticas pequeñas en memoria. Siete pruebas de publicación y evidencia usan dobles de Spark Connect, catálogo y CTAS. La comprobación adicional con la selección local es independiente de las 20 pruebas. Requiere disponer del directorio preparado de E01 y su manifiesto local, excluidos por Git. [Pruebas](../tests/test_reconciliation.py) · [Comprobación de la selección](../tests/check_financial_snapshot.py)

- Facturas: particiones, cobros completos, ausencia, parcial, exceso, pago cero, neto negativo, precisión exacta y fechas.
- Siniestros: ausencia, aprobación cero, pago cero, pagos divididos, déficit, exceso, pago no aprobado, cronología y evaluación duplicada.
- Comisiones: vínculos inconsistentes o ausentes, tasa nula en fixture, base individual, base compartida, empates de redondeo, estados pendientes y prueba no evaluable.
- Publicación: conflicto en el último destino, alteración de snapshot, solo lectura, bloqueo ante totales multiplicados, limpieza de vista, recuperación parcial, omisiones y cambios de versión.

**Límite de la simulación.** Se usa `sqlite3` de la biblioteca estándar en memoria sobre los mismos CTE, uniones, CASE y agregados, con importes en centésimas enteras. El adaptador local reemplaza solo la expresión porcentual por el producto de centésimas y puntos. La función local `round` divide entonces ese producto por 100 con `Decimal` y aplica `ROUND_HALF_UP` al entero de centésimas. `date_add` se reproduce con fechas de Python. Además se recalculan independientemente las comisiones del perfil mediante Decimal y se comprueba el resultado sin tolerancia. La simulación sirve para la muestra acotada. SQLite no reproduce los tipos decimales ni el analizador SQL de Serverless. Los resultados de Spark SQL y Delta se registran por separado en la sección de ejecución remota. Ningún ensayo instala un servicio o escribe en tablas remotas.

## 6. Procedimiento de reproducción en Databricks

La secuencia describe cómo reproducir el lote aprobado en una futura sesión autorizada. Para consultar los resultados del cierre, ver la sección de ejecución remota.

1. Confirmar acceso al catálogo `automotive_insurance` y una ventana sin cambios en Silver y sin otros escritores en conciliación. Usar permisos de lectura y uso sobre Silver, detalle e historial, y permisos de consulta, creación de tablas y acceso a su historial en `reconciliation`. Mantener las capas previas como solo lectura. E04 toma sus entradas de Silver. El notebook de cierre Bronze y las cargas anteriores quedan fuera de la secuencia.
2. En el editor SQL de Databricks, con un responsable autorizado para crear esquemas, ejecutar [06_reconciliation_setup.sql](../notebooks/06_reconciliation_setup.sql). Comprobar `automotive_insurance.reconciliation` en Catalog Explorer. Ante falta de privilegios detenerse. El script es repetible.
3. En **Workspace → Import → File** llevar los siguientes archivos como notebooks fuente a una misma carpeta. Mantener sus nombres base, sin extensión visible y sin duplicados renombrados. Seleccionar **Serverless**. Los primeros cinco son de definiciones y se incluyen con `%run`. Los notebooks de origen ya importados pueden reutilizarse si son las versiones aprobadas. Únicamente se necesitan los notebooks del listado.

   - [00_bronze_contract](../notebooks/00_bronze_contract.py)
   - [03_silver_contract](../notebooks/03_silver_contract.py)
   - [03_silver_quality](../notebooks/03_silver_quality.py)
   - [06_reconciliation_queries](../notebooks/06_reconciliation_queries.py)
   - [06_reconciliation_controls](../notebooks/06_reconciliation_controls.py)
   - [07_reconciliation_ingestion](../notebooks/07_reconciliation_ingestion.py)
   - [08_reconciliation_validation](../notebooks/08_reconciliation_validation.py)

4. Abrir **07** y elegir **Run All una vez**. Esperar dos pasadas. En cada una registrar `E03_FINGERPRINT`, `CARDINALITY`, `CONSERVED`, `BUSINESS`, `WARNINGS`, `E04_PREFLIGHT`, acciones, versiones y `E04_FINGERPRINT`. Si los tres destinos están vacíos se espera `CREATED 3 SKIPPED 0 VALIDATED 0`. La segunda debe producir `CREATED 0 SKIPPED 3 VALIDATED 0` y `E04_IDEMPOTENCY_OK`. Si hubo una interrupción, puede variar el primer reparto. Verificar las siete sumas, la distribución y los controles de la sección 3.
5. Abrir **08** y elegir **Run All**. Este ejecutable vuelve a calcular los tres resultados desde Silver sin publicar tablas. Exigir `CREATED 0 SKIPPED 0 VALIDATED 3`, `E04_VALIDATION_OK` y la misma huella E04 de ambas pasadas anteriores. La comprobación independiente de ejecución comparte las consultas de negocio. Por eso se cotejan además las referencias locales de este informe.
6. Conservar las tres salidas de huellas y resúmenes por tabla, el historial resumido, datos de conservación, estados, controles de fechas y los conteos de presencia de pagos. Ante error, detenerse y compartir solo notebook, celda, código de error y texto depurado. Evitar credenciales, IDs privados, filas individuales y rutas físicas. La evidencia aportada no incluye mediciones de duración ni de consumo de cuota.

### Referencias locales para una reproducción

Las métricas de esta tabla sirven para reproducir los controles sobre la selección aprobada. La sección de ejecución remota identifica cuáles fueron comunicadas por el responsable. La sección 3 presenta los importes y las clasificaciones locales.

| Etiqueta | Referencia local | Control |
|---|---:|---|
| `APPROVED_WITHOUT_PAYMENT` | 155 | Siniestros aprobados sin movimiento |
| `APPROVED_ZERO_NO_PAYMENT` | 47 | Subconjunto anterior con aprobación cero |
| `ZERO_PAID_WITH_MOVEMENT` | 121 | Movimientos presentes por importe cero |
| `SPLIT_RECEIPTS` | 0 | Facturas con más de un cobro |
| `SPLIT_SETTLEMENTS` | 0 | Siniestros con pagos fraccionados |
| `SHARED_BASE_ROWS` | 0 | Comisiones que comparten cobro |
| `COMMISSION_SCALE_CHANGED` | 1694 | Cambios de valor al redondear a dos decimales |
| `AGENT_NOT_EVALUABLE` | 2667 | Vendedor sin evidencia en la proyección |
| `PAID_AS_APPROVED` | 308 | Siniestros pagados por el aprobado |

El control de conteos de E03 detiene el proceso ante una discrepancia en los 155 o los 308. Los demás desvíos descriptivos se deben incluir en la evidencia para revisión. Un conteo de pagos por cero es una observación válida y se distingue de una ausencia de movimiento.

## 7. Aceptación y competencias demostradas

**PASS.** Las tres tablas cumplieron los criterios de grano, conservación de importes, idempotencia y validación independiente. La última operación y la versión se mantuvieron estables. Las pruebas locales con dobles verificaron el comportamiento en caso de corte o conflicto.

### Competencias profesionales

| Competencia | Evidencia concreta |
|---|---|
| Análisis de reglas financieras | Contrastar el SQL del proveedor con la evidencia, identificar el doble descuento de franquicia y distinguir la ausencia de pago de un pago registrado por cero |
| Gestión del riesgo de duplicación | Definir el grano de cada obligación y comparar sus importes antes y después de las uniones |
| Comunicación de límites | Separar hechos observados, desviaciones, alertas y controles sin evidencia suficiente para evaluar |
| Operación y trazabilidad | Definir controles previos, criterios de reanudación y evidencia de aceptación con resultados reales y simulados diferenciados |

### Skills técnicas

| Capacidad | Evidencia |
|---|---|
| PySpark y Spark SQL | CTE de cobros e indemnizaciones, agregación previa, uniones a la izquierda, conteos por ventana y antiuniones de integridad |
| Aritmética decimal | Cálculo sin coma flotante, precisión y escala verificadas, redondeo por comisión y conservación exacta de siete sumas |
| Unity Catalog y Delta Lake en Serverless | Tres CTAS exclusivos de tablas administradas, omisión de equivalentes y verificación de historial y versión |
| Pruebas y reproducibilidad | Doble pasada con identidad estable, comparación multiconjunto, validación de solo lectura y regresión local con datos sintéticos y fallos simulados |

### Límites del cierre

La moneda y la identidad del agente quedan sin confirmar. La tasa porcentual es verificable dentro de la regla sintética documentada. El estado `paid` de una comisión carece de evidencia independiente de desembolso al agente. Para evaluar mora se necesitarían una fecha de corte y criterios de exigibilidad. El alcance aprobado llega a la conciliación financiera de esta instantánea.
