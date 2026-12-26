# Entregable 06 · Databricks Jobs y orquestación

**PASS · ChatGPT Web aprobó Databricks Jobs & Orchestration.** El Job principal terminó en `Succeeded` en **18m 57s**. Las cinco tareas finalizaron correctamente. El inventario independiente confirmó **31 tablas Managed Delta con 254.323 filas**. En el ensayo aislado, `Repair run` recuperó las dos tareas pendientes y conservó el éxito de `start`.

**Observación de cierre.** La política de referencia del ensayo fijaba cero reintentos. Se observó un reintento automático de `controlled_failure` antes de la reparación manual. La causa de esa diferencia sigue sin determinar. La identidad del agente y la moneda conservan las limitaciones documentadas en E05.

[Guía manual y planilla de evidencias](orchestration_runbook_06.md) · [Job principal](../jobs/automotive_insurance_lakehouse.json) · [Ensayo aislado](../jobs/automotive_insurance_recovery_lab.json) · [Pruebas locales](../tests/test_orchestration.py)

## 1. Inventario verificado y referencias de E02 a E05

Se revisaron [README](../README.md), [memoria](../PROJECT_MEMORY.md), [contexto](../CHATGPT_PROJECT_CONTEXT.md), los cuatro informes de cierre, contratos y dependencias de E02 a E05. El repositorio estaba en `main` sobre `ac2023e`, con el cierre de Gold y sin cambios pendientes. E05 fijó el corte aprobado para la prueba de orquestación. El contrato de E06 exige el mismo corte físico.

| Capa | Managed Delta | Filas | Control ya disponible |
|---|---:|---:|---|
| [Bronze](../reports/bronze_validation_02.md) | 10 | 73.434 | 10 CSV, cabeceras, SHA-256, trazabilidad, PK y comparación bidireccional |
| [Silver](silver_review_03.md) | 10 | 73.434 | 55 columnas, diez relaciones y 60 controles críticos reportados al cierre |
| [Reconciliation](financial_review_04.md) | 3 | 36.395 | Grano de los documentos, relaciones, reglas financieras y siete sumas |
| [Gold](gold_review_05.md) | 8 | 71.060 | 3 dimensiones, 5 hechos, 10 roles de fecha, claves y conservación por concepto |
| Total físico | **31** | **254.323** | Cada tabla se cuenta una sola vez, aunque aparezca en varias pasadas |

La consulta independiente de inventario ejecutada en Databricks devolvió **31 resultados `inventory_check = OK`**. En cada destino se observaron el tipo `MANAGED`, el formato `DELTA` y el conteo esperado. Las filas por capa de la tabla anterior suman 254.323. Ese total cuenta los objetos físicos de cada capa y conserva por separado el grano de los documentos y movimientos.

El [verificador local](../jobs/check_evidence.py) calcula el total único desde los contratos aprobados. La consulta SQL contrasta esos mismos contratos con los conteos efectivos y los metadatos del catálogo. El cotejo de las salidas del Job aporta la versión, operación y huella de cada corte.

### Huellas aprobadas y verificadas en E06

```text
E02_FINGERPRINT = 0585838822ce5f8237aa742cfc725db895b02dc5f338636bcb84fb3b84174b22
E03_FINGERPRINT = 091a01771d3820116a31b75086b0535b173aa88cdeac75a6a5a53f695f1b7bf1
E04_FINGERPRINT = f5ef8ab8020b7971dc7fcb567b11bdee2ff1d4b2208ae926a06302809c80d442
E05_FINGERPRINT = 31a7b0adc8cd8e432a32c6cd87461f8c8ae584985618ebf2bb850f49a69d5395
```

Se cotejaron las constantes de Bronze en 03, Silver en 06 y 09 y Reconciliation en 09 con los informes aprobados. Para Gold la referencia externa es el cierre E05. Las cuatro huellas resumen el estado por tabla, con identidad, versión, operación y filas. El contenido se comprueba también mediante los controles propios de cada capa. Con la referencia guardada se puede detectar incluso una recreación con los mismos conteos y versión 0. Una huella de origen impresa por una capa posterior confirma su entrada. La huella del destino se toma de la tarea que lo inspecciona.

Los 15 KPI y la inspección de los siete CSV pertenecen a E05. Los notebooks 12, los setup y las validaciones intermedias 02, 05 y 08 quedan fuera de la cadena. La moneda sigue sin especificar y la identidad del agente continúa sin poder evaluarse.

## 2. Ejecución real del Job principal

El responsable del proyecto confirmó que `automotive_insurance_lakehouse` se ejecutó bajo demanda en Databricks con Serverless Compute, dependencias secuenciales y un máximo de una ejecución concurrente. La revisión de ChatGPT Web utilizó el historial comunicado, las cinco salidas y el resultado de inventario. El estado global fue `Succeeded`.

```mermaid
flowchart LR
    B[bronze_ingestion] --> S[silver_ingestion]
    S --> R[financial_reconciliation]
    R --> G[gold_ingestion]
    G --> V[final_validation]
```

Una tarea empieza cuando su predecesora termina correctamente. La dependencia de `ALL_SUCCESS` transmite el resultado de ejecución. Las tablas Delta y las comprobaciones de cada origen transmiten y verifican el corte entre sesiones. Los logs de una tarea aportan evidencia de aceptación incluso si su estado técnico es satisfactorio.

| Tarea | Notebook | Depende de | Límite por intento | Retries previstos | Control reutilizado |
|---|---|---|---:|---:|---|
| `bronze_ingestion` | [01_bronze_ingestion](../notebooks/01_bronze_ingestion.py) | Raíz | 45 min | 0 | Volumen, CSV y destinos Bronze |
| `silver_ingestion` | [04_silver_ingestion](../notebooks/04_silver_ingestion.py) | bronze_ingestion | 75 min | 0 | Calidad de origen, tipado y destinos Silver |
| `financial_reconciliation` | [07_reconciliation_ingestion](../notebooks/07_reconciliation_ingestion.py) | silver_ingestion | 60 min | 0 | Conciliaciones por documento y movimiento |
| `gold_ingestion` | [10_gold_ingestion](../notebooks/10_gold_ingestion.py) | financial_reconciliation | 90 min | 0 | Dimensiones, hechos y sumas conservadas |
| `final_validation` | [11_gold_validation](../notebooks/11_gold_validation.py) | gold_ingestion | 50 min | 1 | Validación independiente de Gold en lectura |

### Cronología principal y acciones observadas

| Tarea | Estado | Duración | Pasadas internas | Altas por pasada | Acción por pasada | Huella de destino |
|---|---|---:|---:|---:|---|---|
| `bronze_ingestion` | `Succeeded` | 2m 22s | 2 | 0 | `10 SKIPPED` | E02 · 2 coincidencias |
| `silver_ingestion` | `Succeeded` | 4m 18s | 2 | 0 | `10 SKIPPED` | E03 · 2 coincidencias |
| `financial_reconciliation` | `Succeeded` | 3m 45s | 2 | 0 | `3 SKIPPED` | E04 · 2 coincidencias |
| `gold_ingestion` | `Succeeded` | 5m 37s | 2 | 0 | `8 SKIPPED` | E05 · 2 coincidencias |
| `final_validation` | `Succeeded` | 2m 50s | 1 | 0 | `8 VALIDATED` | E05 · 1 coincidencia |

La suma de las duraciones individuales es **18m 52s**. El tiempo total informado por Lakeflow es **18m 57s**. Se conserva la diferencia de cinco segundos sin atribuirle una causa. Las dos pasadas internas de las cuatro primeras tareas son llamadas del notebook. La evidencia suministrada acredita el éxito de cada tarea y deja sin determinar sus cantidades de intentos y reintentos automáticos. La duración y el número de archivos de salida tampoco permiten deducir esos valores.

Las ocho pasadas de ingesta registraron **cero altas y 62 omisiones** en total, 31 en cada recorrido del conjunto. La validación final revisó ocho destinos Gold en lectura. Todas las líneas de detalle cotejadas conservaron la versión 0 y la operación histórica `CREATE TABLE AS SELECT`. La combinación de acciones, versiones y huellas confirma que se reutilizó el inventario aprobado.

### Cotejo local de salidas reales

Se conservaron cinco archivos en `reports/e06/principal/`, uno por tarea. Se volvió a ejecutar exclusivamente el cotejo de texto durante el cierre. El programa leyó los contratos y las evidencias locales sin conexión al workspace. Los archivos originales quedan en el directorio privado excluido de Git.

```powershell
python -B jobs/check_evidence.py reports/e06/principal
```

```text
OUTPUT_MATCH bronze_ingestion
OUTPUT_MATCH silver_ingestion
OUTPUT_MATCH financial_reconciliation
OUTPUT_MATCH gold_ingestion
OUTPUT_MATCH final_validation
Inventario único 31 tablas 254323 filas
```

El verificador comprueba las acciones por tabla y pasada, el historial informado y las referencias de origen y destino. Las cuatro huellas coincidieron con los cierres de E02 a E05. En particular, el resultado de Gold se repitió al validar en lectura independiente. La historia de intentos corresponde a la interfaz nativa de Lakeflow.

### Calidad registrada en las salidas

- **Bronze.** Los dos controles del snapshot confirmaron las diez tablas, 73.434 filas y cero diferencias o claves primarias repetidas.
- **Silver.** En ambas pasadas, todas las mediciones de severidad `ERROR` tienen valor 0. Se conserva la distinción entre severidad del control y número de incumplimientos.
- **Reconciliation.** Las dos pasadas conservaron siete conceptos financieros. Los controles de advertencias de facturas, siniestros y comisiones registraron cero incidencias.
- **Gold.** Se comprobaron los diez roles temporales, las claves y las siete sumas de conservación en las dos pasadas y en `final_validation`. La lectura independiente confirmó `E05_VALIDATION_OK 8 VALIDATED`.

### Configuración versionada del principal

**Configuración de referencia.** Dos definiciones autónomas de Jobs API 2.2, con origen `WORKSPACE`. En Notebook se omite la definición de clúster para seleccionar Serverless. Confirmar el valor efectivo en la interfaz de cada tarea. Ambos Jobs se lanzan bajo demanda. El snapshot estático justifica evitar activaciones periódicas. Cada uno tiene `max_concurrent_runs = 1` y `queue.enabled = false`. Un segundo disparo ante saturación puede omitirse. Así se evita una ejecución diferida después de la ventana de control. La exclusión es por Job. Coordinar también notebooks interactivos y otros escritores.

**Presupuesto de tiempo.** Los 45 minutos de Bronze cubren lectura de diez CSV y comparación completa. Los 75 de Silver cubren calidad y reconstrucción de diez proyecciones. Los 60 de conciliación cubren siete conceptos y relaciones. Gold recibe 90 por los diez roles temporales, las comprobaciones por clave y los destinos. La lectura final reconstruye las ocho tablas esperadas en una pasada, con 50 minutos. Se asignan 22.800 s al Job. Las cinco tareas suman 320 minutos, con 50 extra para un segundo intento de validación y margen para espera y transición. Son topes iniciales operativos. Las cinco duraciones observadas quedaron dentro de los límites propuestos. Un único run aporta una primera referencia de tiempos.

### Política de reintentos prevista en los JSON

Las tareas 01, 04, 07 y 10 invocan explícitamente sus funciones de dos pasadas. La primera comprueba los destinos ya presentes y puede crear por CTAS exclusivo los ausentes. La segunda exige que todas las tablas se omitan y que coincidan sus estados. El notebook 11 recalcula Gold en modo de lectura y vuelve a comprobar los orígenes Silver y Reconciliation. La validación final cubre las ocho tablas Gold. Para las otras 23 se necesita además la evidencia de las cuatro tareas anteriores.

**Decisión para E06.** Se conservan las dos pasadas y nueve comprobaciones de salida en total (dos por cada ingesta y una de validación Gold). Esto aumenta la duración y la exposición a cuotas, a cambio de comprobar una segunda lectura completa en el mismo intento. Una pasada interna es parte del código validado. Los intentos y las reparaciones pertenecen al historial de Jobs.

**Propuesta sujeta a aprobación.** Si el costo observado lo justifica, evaluar un parámetro de modo de ejecución con valor predeterminado doble. La variante para este corte exigiría destinos completos, lectura estricta, controles de esquema, contenido, grano, calidad e importes y contraste de los cuatro estados con las huellas aprobadas antes y después de cada etapa. Haría falta separar la definición de Bronze de su llamada final, probar el cambio sobre un corte aislado y demostrar equivalencia a las dos pasadas. Una pasada simple que omite la comparación pierde una garantía. La propuesta queda fuera del código de E06.

| Grupo | `max_retries` | Intervalo mínimo | Al vencer el timeout | Autooptimización prevista |
|---|---:|---|---|---|
| Publicaciones 01, 04, 07 y 10 | 0 | Inaplicable | Detener | Desactivada |
| Lectura 11 | 1 | 120.000 ms entre inicios | Detener | Desactivada |
| Las tres tareas de laboratorio | 0 | Inaplicable | Detener | Desactivada |

Las publicaciones pueden encontrar errores de contrato o cortes parciales. Conviene revisar sus salidas antes de repetir una escritura. La lectura independiente admite un intento adicional ante un fallo transitorio. La política nativa puede repetir también un fallo determinista, por eso se revisa la causa de cada intento. `retry_on_timeout = false` y `disable_auto_optimization = true` en todas las tareas limitan las repeticiones. El mínimo se cuenta desde el inicio del intento fallido. Un intento adicional real requiere evidencia del historial. Una reparación se registra por separado.

### Recuperación selectiva en `automotive_insurance_recovery_test`

El Job remoto de prueba se identificó como `automotive_insurance_recovery_test`. El [JSON local del laboratorio](../jobs/automotive_insurance_recovery_lab.json) conserva el nombre de diseño `automotive_insurance_recovery_lab`. El cierre distingue el nombre utilizado en Databricks de la plantilla original. La prueba provocó un error intencional en la segunda tarea de una sonda aislada del Lakehouse. El pipeline principal completó su ejecución con éxito.

```mermaid
flowchart LR
    A[start] --> B[controlled_failure]
    B --> C[downstream_validation]
```

Las tres tareas reutilizan [13_recovery_probe](../notebooks/13_recovery_probe.py). Es el único notebook nuevo. Lee dos widgets, valida sus valores, imprime una marca o lanza una excepción intencional. Cada tarea define `stage` con su propia clave. El Job define `inject_failure` con el texto `false` como valor inicial. Solo `controlled_failure` provoca el error al recibir `true`. Su dependiente usa `ALL_SUCCESS`. El historial debe probar que `start` se ejecutó una sola vez. El laboratorio carece de acceso programático a las capas, módulos de ingesta y tablas de control. Cada tarea dispone de 600 s para el arranque Serverless y una operación de Python. Los 2.100 s del Job cubren los tres arranques y cinco minutos de margen.

#### Fallo observado y reparación sobre la misma ejecución

| Tarea | Ejecución inicial · 1m 26s | Repair run con `inject_failure=false` |
|---|---|---|
| `start` | `Succeeded` en 10 s | Conservó su éxito original. Se excluyó de la selección y no se repitió |
| `controlled_failure` | `Failed` con `E06_INTENTIONAL_FAILURE`. Dos intentos fallidos, incluido un retry automático | Seleccionada y completada con `Succeeded` |
| `downstream_validation` | `Upstream failed` por dependencia, sin ejecutar el notebook | Seleccionada y completada con `Succeeded` |

La ejecución reparada terminó en **`Succeeded`**. Lakeflow informó **1m 42s acumulados** y **`Rows written = 0`** para el ensayo. El tiempo acumulado comprende el historial de la ejecución. La evidencia disponible permite registrar los totales de ambas etapas y los 10 s de la primera tarea. Las duraciones desglosadas de los demás intentos quedan sin determinar.

#### Observación documental sobre los retries

| Ámbito | Política prevista en los archivos | Evidencia efectiva |
|---|---|---|
| Ingestas del principal | `max_retries = 0` | Cuatro tareas exitosas. Cantidad de intentos y retries sin verificar |
| Validación final | `max_retries = 1`, intervalo mínimo de 120.000 ms | Tarea exitosa. Se desconoce si se utilizó el retry admitido |
| Laboratorio | `max_retries = 0` en los tres nodos, `disable_auto_optimization = true` y `retry_on_timeout = false` | La tarea central tuvo un intento fallido inicial y un reintento automático fallido antes de la reparación |

El parámetro de fallo explica la excepción deliberada. La causa del reintento adicional permanece **sin confirmar**. Los JSON documentan la política diseñada. Para resolver la discrepancia haría falta comparar los valores efectivos del Job y el historial de sus intentos en el momento de la prueba. Se conserva la configuración original para mantener la trazabilidad. La selección manual de las dos tareas pendientes con `Repair run` constituye un evento de recuperación independiente del retry automático.

La aprobación de E06 incluye esta observación. El ensayo demuestra recuperación selectiva de una dependencia bloqueada y de su predecesora fallida en un entorno sin escrituras de datos. La recuperación ante una publicación parcial de una capa de negocio queda fuera de lo demostrado por esta sonda.

### Alcance de la reutilización

El principal utiliza doce notebooks fuente existentes, cinco de entrada y siete de definiciones. El control de publicación corre dentro de la tarea correspondiente. Los esquemas ya existen y la selección de origen permanece en Unity Catalog. Los nombres de los destinos están limitados por los contratos aprobados. Cada tarea opera en su propia sesión. Una dependencia de Jobs garantiza orden y condición de éxito, mientras que la verificación de fuentes detecta cambios de corte.

La [planilla de ejecución](orchestration_runbook_06.md) cruza cinco salidas del Job principal con el inicio, el fallo y la reparación del laboratorio. El conteo de intentos proviene de la matriz de Lakeflow. Las métricas de calidad, acciones y huellas se toman de las salidas de los notebooks. La comparación de versiones requiere además el historial Delta y el inventario.

## 3. Compatibilidad y restricciones

La [documentación de Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) establece cómputo Serverless, hasta cinco tareas de Jobs simultáneas por cuenta y cuotas de uso justo. Una cadena lineal consume como máximo una tarea simultánea del grafo. La cantidad de tareas definidas no equivale a concurrencia. La cuota también depende del resto de la cuenta. Free Edition puede suspender cómputo durante el resto del día o, en casos extremos, del mes. Ante un límite, detener la prueba, cancelar intentos pendientes si corresponde, registrar el límite y esperar el restablecimiento. Toda migración de modalidad requiere aprobación previa.

| Riesgo al pasar del entorno interactivo a Jobs | Comprobación o mitigación |
|---|---|
| Estado de sesión, directorio y dependencias relativos | Las cinco tareas cargan sus propios módulos con `%run ./...`. Importar como notebooks fuente vecinos, conservar las celdas independientes y verificar los nombres literales. Las vistas son temporales de cada sesión. La ruta de archivos de entrada usa el volumen UC absoluto |
| Spark Connect, API y versión de runtime | E02 resolvió `errorifexists` con CTAS exclusivo. El código reutilizado usa DataFrames, SQL e historial Delta. Confirmar conectividad a volúmenes, permisos y visibilidad del catálogo mediante el Run as efectivo. El runtime Serverless se actualiza |
| Permisos distintos del autor | Validar acceso de ejecución y lectura antes del primer disparo. El historial y las fuentes forman parte del contrato. La falta de una tabla no se corrige automáticamente dentro del ensayo |
| Snapshot incompleto o escritor concurrente | Los notebooks de ingesta incluyen CTAS para recuperación. El Job se ensaya solo sobre los 31 objetos existentes. Verificar inventario antes y después, con ventana exclusiva. Detener ante `CREATED` positivo o deriva de versión |
| Autooptimización, tiempo o uso justo | Verificar la configuración efectiva de los ocho nodos. Si falta una opción necesaria o la UI cambia la política, documentar la discrepancia y detener el ensayo |
| Salida truncada o historial efímero | Guardar en privado la matriz de ejecución y los mensajes completos por intento. Una ausencia de evidencia deja el criterio sin verificar |
| Reparación con otra revisión de código | Congelar notebooks, grafo, parámetros ajenos al fallo y permisos durante la demostración. Confirmar que solo se ejecutan la segunda y tercera tareas del laboratorio |

### Documentación oficial revisada

- [Cómputo Serverless para Jobs](https://docs.databricks.com/aws/en/jobs/run-serverless-jobs) y [limitaciones de Serverless](https://docs.databricks.com/aws/en/compute/serverless/limitations) para analizar reintentos adicionales, Spark Connect y sesiones.
- [Ejemplos de configuración Serverless](https://docs.databricks.com/aws/en/dev-tools/bundles/examples) y [Jobs API · Create](https://docs.databricks.com/api/workspace/jobs/create) para los campos de las dos definiciones. [Jobs API 2.2](https://docs.databricks.com/aws/en/reference/jobs-api-2-2-updates) documenta el comportamiento de cola.
- [Dependencias de tareas](https://docs.databricks.com/aws/en/jobs/run-if) y [configuración del Job](https://docs.databricks.com/aws/en/jobs/configure-job) para condiciones de éxito, concurrencia y creación manual.
- [Notebooks y %run](https://docs.databricks.com/aws/en/notebooks/notebook-workflows), [parámetros de Job](https://docs.databricks.com/aws/en/jobs/job-parameters) y [widgets](https://docs.databricks.com/aws/en/dev-tools/databricks-utils/) para la resolución de dependencias y los parámetros de la sonda.
- [Monitoreo nativo](https://docs.databricks.com/aws/en/jobs/monitor) y [Repair run](https://docs.databricks.com/aws/en/jobs/repair-job-failures) para los criterios de evidencia y recuperación.

La [guía de operación](orchestration_runbook_06.md) conserva el procedimiento reproducible y la plantilla para otra revisión autorizada. La política de referencia y el reintento registrado en el laboratorio se documentan por separado en este informe.

## 4. Pruebas y límites de la evidencia

El informe local previo registró **23 pruebas específicas de E06 aprobadas** con Python y la biblioteca estándar. El comando de referencia fue `python -B -W error::ResourceWarning -m unittest discover -s tests -p test_orchestration.py`.

| Grupo | Casos | Cobertura |
|---|---:|---|
| Configuración | 11 | Dos DAG, claves, dependencias, ciclos, orden, concurrencia, cola, ejecución manual, Serverless, política de retry y timeouts, rutas, llamadas de dos pasadas, lectura final, SQL estático, huellas e inventario |
| Sonda | 5 | Inyección mediante widgets simulados, aislamiento, validación estricta, error previsto y ruta corregida |
| Evidencia sintética | 7 | Pasadas, detalle faltante o duplicado, alta inesperada, versión y operación, discrepancia de huella, severidad Silver, fuentes, conciliación, Gold y validación independiente |

El [cotejador](../jobs/check_evidence.py) usa literales de contratos y huellas de los cierres anteriores. Las pruebas previas usaron SQLite en memoria, widgets simulados y mensajes sintéticos. En el cierre se aplicó ese mismo programa a las cinco salidas reales. Las evidencias de Serverless, las dependencias y la reparación proceden de Databricks. Los tiempos y el historial de reparación fueron comunicados por el responsable del proyecto.

## 5. Competencias profesionales

- Definir criterios de publicación y recuperación que distinguen fallos de datos de fallos operativos y conservan la evidencia de cada intento.
- Priorizar continuidad y costo ante límites de cómputo, con una decisión explícita sobre las pasadas internas y el alcance de la reparación.
- Planificar un fallo reversible y demostrar la recuperación de las tareas afectadas sin repetir trabajo exitoso ni escribir filas.

## 6. Skills técnicas

- Modelado de dependencias en Lakeflow Jobs, parámetros de notebooks, Serverless, timeouts, reintentos acotados y ejecución bajo demanda.
- Lectura del historial Delta, comparación de estados, control de calidad y diagnóstico de fallos mediante la cronología nativa.
- JSON versionable, pruebas de grafos con `graphlib`, inspección con `ast`, simulación con `unittest` e inventario de Unity Catalog.

## 7. Decisión de cierre

**E06 · PASS con observación documental sobre reintentos.** La secuencia principal, el cotejo contra E02–E05, el inventario independiente y la reparación selectiva cumplen los criterios aprobados por ChatGPT Web. Quedan indeterminados los intentos por tarea del principal y la causa del retry automático del laboratorio. El proyecto queda cerrado hasta E06 inclusive.
