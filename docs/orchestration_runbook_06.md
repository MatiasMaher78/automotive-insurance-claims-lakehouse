# E06 · Guía de operación y registro de evidencias

**E06 · PASS.** Los resultados reales y las duraciones se registran en el [informe de cierre](orchestration_review_06.md). Esta guía conserva el procedimiento previsto para reproducir la prueba con autorización independiente. Las matrices finales son plantillas en blanco para futuras ejecuciones.

**Diferencia observada en el laboratorio.** El Job remoto `automotive_insurance_recovery_test` registró dos intentos fallidos de `controlled_failure` antes de la reparación, con un retry automático. La plantilla local `automotive_insurance_recovery_lab` prevé cero retries. La causa de la diferencia sigue abierta. Distinguir siempre la política del JSON, el historial observado y las tareas seleccionadas en la reparación.

## A. Verificar el corte sin activar los Jobs

1. Comprobar Free Edition, disponibilidad de Serverless, Unity Catalog, Jobs & Pipelines y el historial de ejecuciones. Reservar una ventana sin escritores, tareas de otros proyectos ni ejecuciones manuales de ingesta. Separar el Job principal y el ensayo. Una limitación de capacidad, de permisos de reparación o de cuota obliga a detenerse y documentar el punto exacto. Mantener Free Edition.
2. Usar la identidad efectiva de **Run as** y comprobar acceso a los notebooks, `USE CATALOG`, `USE SCHEMA`, `SELECT`, lectura de metadatos, `DESCRIBE DETAIL`, `DESCRIBE HISTORY` y `READ VOLUME` sobre la entrada aprobada. Preferir una identidad de lectura con visibilidad completa de los 31 destinos y sin privilegios de creación ni modificación. Si la cuenta dispone solo del propietario con privilegios heredados, registrar esa limitación y extremar el control de inventario. Revisar los [permisos del Job](https://docs.databricks.com/aws/en/jobs/privileges) y los [privilegios UC](https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/privileges-reference).
3. Confirmar el catálogo `automotive_insurance`, los esquemas existentes, el volumen administrado y los diez CSV aprobados bajo `/Volumes/automotive_insurance/landing/insurance_source/insurance_v2_100k_auto`. Los nombres, los tamaños y las huellas se conservan en [00](../notebooks/00_bronze_contract.py). El pipeline Bronze vuelve a comprobar los archivos. Omitir scripts de setup, carga de archivos y análisis 12.
4. Desde la raíz local, ejecutar el comando de abajo para **imprimir** un SELECT de inventario. Tras la autorización remota, copiar el SQL en el editor de Databricks o en una celda SQL de lectura con la misma identidad. Guardar los 31 resultados de inventario antes y después del ensayo. Una tabla ausente provoca un error de resolución. Una diferencia de conteo, tipo o formato da `REVIEW`. Exigir 31 valores `OK`, 254.323 filas y los cuatro subtotales del informe. Revisar además las tablas visibles en los cuatro esquemas para detectar objetos extra o privilegios incompletos.
5. Verificar el último historial por objeto con `DESCRIBE HISTORY automotive_insurance.gold.dim_date LIMIT 1`, sustituyendo capa y tabla para los 31 objetos, o mediante la pestaña de historial del catálogo. Comparar versión 0 y `CREATE TABLE AS SELECT` antes y después. Revisar también la hora de la última modificación. Guardar solo esquema, tabla, filas, versión y operación. La consulta de inventario comprende conteos y metadatos. La huella completa requiere las salidas de las tareas. [Metadatos de tablas](https://docs.databricks.com/aws/en/sql/language-manual/information-schema/tables) · [Historial Delta](https://docs.databricks.com/aws/en/tables/history)

```powershell
python -B jobs/check_evidence.py --inventory-sql
```

**Condición para avanzar.** Si falta un destino, el control local de inventario queda incompleto o existe divergencia, detenerse antes de Run now. Los notebooks de ingesta tienen capacidad de crear destinos faltantes por CTAS. La exclusión de ejecuciones simultáneas del mismo Job no protege frente a otros escritores. Con una identidad propietaria persiste el riesgo de cambio entre la inspección y la ejecución. Mantener los 31 objetos aprobados y escalar el incidente.

## B. Cargar definiciones y configurar el Job principal

[JSON del principal](../jobs/automotive_insurance_lakehouse.json) · [JSON del laboratorio](../jobs/automotive_insurance_recovery_lab.json)

1. Trabajar con una carpeta compartida de acceso restringido. Los JSON utilizan `/Workspace/Shared/automotive_insurance/notebooks` como ruta de referencia de Workspace. Seleccionar las rutas reales desde el explorador si la revisión aprobada ya está en otra carpeta. En una copia local privada del JSON, ajustar únicamente el prefijo si corresponde. Evitar sobrescribir notebooks validados y descartar ediciones mientras dure la prueba.
2. Confirmar que los fuentes Python aparecen como notebooks Databricks y sus nombres coinciden con cada `notebook_path`. Si se importan como simples archivos de texto o con una extensión visible diferente, comprobar que cada `%run ./nombre` se resuelve como notebook vecino. Mantener en la misma carpeta los cinco notebooks de entrada y estos módulos compartidos.

[00_bronze_contract](../notebooks/00_bronze_contract.py), [03_silver_contract](../notebooks/03_silver_contract.py), [03_silver_quality](../notebooks/03_silver_quality.py), [06_reconciliation_queries](../notebooks/06_reconciliation_queries.py), [06_reconciliation_controls](../notebooks/06_reconciliation_controls.py), [09_gold_model](../notebooks/09_gold_model.py), [09_gold_controls](../notebooks/09_gold_controls.py).

3. Revisar que la importación haya conservado las separaciones de celda y los `%run` como comandos independientes. Verificar en especial la fuente del volumen, las vistas temporales y la compatibilidad Serverless del acceso a las tablas desde cada tarea. El grafo espera parámetros y salidas del historial nativo. Las cinco tareas principales funcionan sin widgets ni variables heredadas de una sesión interactiva.
4. Tras la aprobación, entrar en **Jobs & Pipelines → Create → Job**. Asignar `automotive_insurance_lakehouse` como nombre. Crear las tareas en el orden de la tabla, con tipo Notebook, origen Workspace y cómputo Serverless. Seleccionar el notebook indicado, agregar una sola dependencia directa salvo para la raíz y configurar **Run if → All succeeded**. Guardar cada tarea y revisar el grafo.
5. En Job details fijar `Maximum concurrent runs` en 1 y desactivar Queue. Configurar Timeout del Job en 22.800 s (6 h 20 min). Dejar sin schedule, trigger ni modo continuo. Verificar el Run as, permisos de operación y límites del workspace. Los JSON son cuerpos de referencia para [Jobs API 2.2](https://docs.databricks.com/api/workspace/jobs/create). En la UI se reproducen los campos manualmente. Para Serverless se omiten clúster, pools, librerías y políticas personales.
6. En cada tarea, entrar en **Retries → Add/Edit** y desmarcar **Enable serverless auto-optimization**. Reproducir los valores de la tabla. Desmarcar los reintentos al vencer el timeout. En `final_validation` ingresar 120 segundos si la UI pide segundos o dos minutos si muestra minutos. En JSON son 120.000 milisegundos. Volver a abrir la configuración guardada y revisar versión efectiva frente al JSON. Si alguna opción es incompatible o el nombre de la tarea difiere, registrar el desvío y resolverlo antes del disparo.

| Task key | Notebook | Depends on | Timeout s | Max retries |
|---|---|---|---:|---:|
| `bronze_ingestion` | [01_bronze_ingestion](../notebooks/01_bronze_ingestion.py) | Raíz | 2700 | 0 |
| `silver_ingestion` | [04_silver_ingestion](../notebooks/04_silver_ingestion.py) | bronze_ingestion | 4500 | 0 |
| `financial_reconciliation` | [07_reconciliation_ingestion](../notebooks/07_reconciliation_ingestion.py) | silver_ingestion | 3600 | 0 |
| `gold_ingestion` | [10_gold_ingestion](../notebooks/10_gold_ingestion.py) | financial_reconciliation | 5400 | 0 |
| `final_validation` | [11_gold_validation](../notebooks/11_gold_validation.py) | gold_ingestion | 3000 | 1 |

La edición gratuita permite hasta cinco tareas simultáneas en la cuenta según los [límites publicados](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations). El Job las ejecuta en serie. Revisar capacidad efectiva y permisos antes del lanzamiento. La [cola de Jobs](https://docs.databricks.com/aws/en/jobs/configure-job) puede diferir ejecuciones cuando se habilita. E06 la deshabilita para evitar disparos atrasados.

## C. Procedimiento de ejecución principal

Elegir **Run now** una vez. Abrir la ejecución en **Runs**, capturar el DAG y la cronología. Entrar en la salida de cada tarea y separar intentos, incluida cualquier terminación temprana. Registrar tiempos UTC, duración por tarea y total según la UI. El historial muestra el orden real, la salida del notebook y los errores por intento. Confirmar que cada inicio fue posterior al éxito del predecesor y que el conjunto terminó en `Succeeded`.

### Criterios sobre el snapshot ya publicado

| Salida | Acciones esperadas por pasada | Calidad y trazabilidad por revisar |
|---|---|---|
| 01 | Dos veces `CREATED 0 SKIPPED 10` | `FILES_OK`, `SNAPSHOT_OK`, diez CSV, 55 columnas, 73.434 filas, cero diferencias y PK repetidas, E02 y `IDEMPOTENCY_OK` |
| 04 | Dos veces `CREATED 0 SKIPPED 10` | `PREFLIGHT_OK`, métricas `ERROR` en cero, diez FK, hallazgos y `SILVER_OK`. E02, E03 y `SILVER_IDEMPOTENCY_OK` |
| 07 | Dos veces `CREATED 0 SKIPPED 3 VALIDATED 0` | E03, `CARDINALITY`, siete `CONSERVED`, `BUSINESS`, `WARNINGS` y `E04_IDEMPOTENCY_OK` con E04 estable |
| 10 | Dos veces `CREATED 0 SKIPPED 8 VALIDATED 0` | Fuentes Silver y Reconciliation, ocho granos, diez roles, siete `GOLD_CONSERVED`, `GOLD_COUNTS` y `E05_IDEMPOTENCY_OK` con E05 estable |
| 11 | Una vez `CREATED 0 SKIPPED 0 VALIDATED 8` | Fuentes comprobadas, `E05_VALIDATION_OK 8 VALIDATED` y misma huella Gold en sesión independiente |

De cada tabla deben constar nombre, filas, acción, versión y operación. En las ocho pasadas de publicación se esperan 62 omisiones acumuladas. El 11 valida ocho tablas adicionales en lectura. El inventario único comprende 31 destinos. Cada tarea de ingesta debe imprimir dos veces la huella aprobada de su propia capa. El 11 imprime una vez la de Gold. Capturar también todas las huellas de origen que aparecen en las tareas posteriores.

Comparar los valores exactos con [las cuatro referencias del informe](orchestration_review_06.md#huellas-aprobadas-y-verificadas-en-e06). Registrar cero creaciones y cero cambios de versión desde el inicio, aun en un intento fallido previo. Un resultado técnico exitoso con una tabla creada por la primera pasada deja incumplido el criterio de conservación. El estado histórico CTAS de versión 0 se distingue de una acción `CREATED` dentro de E06 por la combinación de historial, huella y acciones.

En Silver, `ERROR` identifica la severidad del control. Leer también la cifra. Un valor positivo detiene el proceso. Registrar controles críticos efectivamente observados y desviaciones `WARNING`. En E04 revisar los siete importes del [cierre financiero](financial_review_04.md), las siete sumas de Gold y las advertencias financieras y temporales. Preservar como referencia los 155 aprobados sin movimiento, 121 liquidaciones en cero, 1.694 variaciones por redondeo y 2.667 agentes no evaluables. Ante una ausencia de líneas, solicitar el registro completo antes de aceptar la ejecución.

### Si falla una tarea del Job principal

**Preservar la primera causa.** En la vista de ejecución identificar la primera tarea con error y guardar el intento original, su duración y las últimas líneas de calidad. Una dependiente bloqueada puede carecer de salida de notebook. Ante discrepancias de contenido, destinos ausentes, creaciones, huellas nuevas o cambios de versión detener el flujo y revisar el historial. Registrar el incidente y proteger las tablas existentes.

**Distinguir política y ejecución.** Para 11 hay hasta dos intentos si el error admite retry. Si la primera lectura falla y la segunda tiene éxito, registrar dos intentos, un retry automático y cero reparaciones. Si todas las tareas empiezan y terminan a la primera, registrar un intento por tarea y cero retries efectivos solo si el historial lo confirma. En el laboratorio, el nuevo intento de controlled_failure es una reparación manual. Los límites declarados, las pasadas internas y el número real de ejecuciones se registran por separado.

**Preservar versiones.** Antes de una eventual reparación autorizada del principal, verificar el inventario, las fuentes, la revisión de código y el alcance de las tareas seleccionadas. Una corrida incompleta o truncada mantiene el estado pendiente de evidencia. Para el cierre exigir la corrida completa de las cinco tareas y el historial del laboratorio.

### Cotejo auxiliar de los mensajes completos

Ejecutar desde la raíz del proyecto con Python 3.10 o posterior, los notebooks E02–E05 y sus informes de cierre disponibles. El programa compara salidas sin conectarse a Databricks.

Tras guardar la evidencia nativa, preparar localmente cinco textos UTF-8 con la salida de consola de cada intento final exitoso. Mantener el orden original y las dos pasadas dentro de la misma salida. Los nombres de archivo corresponden a cada `task_key` seguido de `.txt`. Usar `reports/e06/principal/` bajo la raíz del repositorio, ignorado por Git. Omitir el código de las celdas, HTML, enlaces, identificadores de sesión, secretos y datos personales. Conservar las líneas de operación, detalle, huellas, calidad y resúmenes tal como se imprimieron. Cada salida se guarda por separado. Conservar también cualquier intento fallido previo en el historial.

```powershell
python -B jobs/check_evidence.py reports/e06/principal
```

El [cotejador local](../jobs/check_evidence.py) contrasta el inventario esperado por pasada, multiplicidad, versión 0, última operación, huellas de destino, orígenes observables y cierre de cada tarea. Exige medidas Silver de severidad ERROR con cero incumplimientos. Devuelve código 1 con evidencia ausente o discrepante. El texto `OUTPUT_MATCH` indica coincidencia local del extracto. Completar además la inspección de los tiempos, acciones de intentos anteriores, vínculos, advertencias, sumas, estado del Job e historial Delta. El cotejo de texto depende del formato y de la procedencia del material. Si Serverless trunca una salida, investigar la evidencia faltante y registrar la limitación.

Una comparación de texto sintético sirve para probar el cotejador. La aceptación exige verificar que las salidas correspondan a los intentos visibles en el historial nativo del mismo Job.

## D. Procedimiento de recuperación aislada

1. La definición de referencia utiliza el nombre `automotive_insurance_recovery_lab`. Seleccionar únicamente [13_recovery_probe](../notebooks/13_recovery_probe.py) en las tres tareas. Importar como notebook Python fuente. Sin dependencias de los notebooks de datos. Confirmar el mismo límite de concurrencia, cola apagada, activación manual, Serverless, autooptimización desactivada y `max_retries = 0` en las tres tareas. Job de 2.100 s y 600 s por tarea, sin retry por timeout.
2. Definir en el Job `inject_failure` con valor por defecto `false` de tipo texto. Añadir el parámetro de tarea `stage` en las tres tareas con el valor que figura en su fila. Los parámetros de Job se propagan a los notebooks. Mantener las claves distintas para que el valor de Job no reemplace la etapa. Usar exactamente `true` y `false` en minúsculas.
3. Crear el grafo lineal de abajo con `ALL_SUCCESS`. Revisar su definición y elegir **Run now with different parameters** con `inject_failure = true`. Esperar la finalización y conservar la salida del primer intento, incluido el error controlado. Una indisponibilidad de cómputo o un error de permisos invalida la demostración.
4. Abrir **la misma ejecución fallida** en Runs. Pulsar **Repair run**. Examinar la selección de tareas pendientes y cambiar `inject_failure` a `false` en los parámetros de la reparación. Confirmar que `start` queda fuera de la selección y que se incluyen `controlled_failure` y `downstream_validation`. Si falta el control para sustituir el parámetro, detenerse y documentar la UI disponible. Mantener el grafo, sus fuentes y permisos. Iniciar la reparación.
5. En el historial de esa ejecución verificar que solo las tareas segunda y tercera se ejecutaron durante la reparación. Conservar la ejecución original fallida, la entrada de reparación, los valores efectivos de los widgets y la duración de cada intento. Una nueva ejecución independiente pierde la demostración de reparación parcial. Revisar de nuevo el historial de los destinos al terminar.

| Task key y valor de `stage` | Predecesor | Primer intento con `true` | Repair run con `false` |
|---|---|---|---|
| `start` | Raíz | `E06_PROBE_OK start` | Conservar su éxito original y un único intento total |
| `controlled_failure` | `start` | `E06_INTENTIONAL_FAILURE` en RuntimeError | `E06_PROBE_OK controlled_failure` |
| `downstream_validation` | `controlled_failure` | `Upstream failed`, sin ejecutar el notebook | `E06_PROBE_OK downstream_validation` |
| Job | Cadena completa | Fallo controlado y cero reintentos automáticos previstos por la plantilla | Éxito del run reparado, una reparación manual |

La UI puede resumir tareas bloqueadas con etiquetas diferentes. Registrar la causa, el estado literal y la ausencia de intento de la dependiente. El parámetro que produce el fallo queda constante en todos los intentos de la misma ejecución hasta corregirlo. [Parámetros de Jobs](https://docs.databricks.com/aws/en/jobs/job-parameters) · [Condiciones de dependencia](https://docs.databricks.com/aws/en/jobs/run-if) · [Reparación de tareas fallidas y dependientes](https://docs.databricks.com/aws/en/jobs/repair-job-failures)

## E. Plantillas reutilizables para una futura ejecución autorizada

Guardar evidencia privada en la cuenta autorizada. Compartir una copia depurada, sin URL del workspace, valores de autenticación, rutas personales, IDs físicos ni filas de negocio. Usar alias locales para relacionar los eventos. Las referencias públicas se limitan a mensajes, nombres técnicos, agregados y huellas aprobadas.

| Ejecución | Estado nativo | Inicio y fin UTC | Duración total | Intentos, causa y reparación | Evidencia depurada |
|---|---|---|---|---|---|
| Principal | Por completar | — | — | — | — |
| Laboratorio inicial | Por completar | — | — | — | — |
| Reparación del mismo laboratorio | Por completar | — | — | — | — |

Las cifras de la columna de retries corresponden a la política prevista. Registrar el ajuste efectivo visible en el workspace por separado. Mantener como `sin verificar` todo conteo de intentos que no figure en el historial.

| Tarea | Predecesor observado | Estado y causa | Inicio y fin UTC · duración | Retries previstos en JSON | Intentos observados · retries reales | Reparación |
|---|---|---|---|---:|---|---|
| bronze_ingestion | — | Por completar | — | 0 | — | — |
| silver_ingestion | — | Por completar | — | 0 | — | — |
| financial_reconciliation | — | Por completar | — | 0 | — | — |
| gold_ingestion | — | Por completar | — | 0 | — | — |
| final_validation | — | Por completar | — | 1 | — | — |
| start | — | Por completar | — | 0 | — | — |
| controlled_failure | — | Por completar | — | 0 | — | — |
| downstream_validation | — | Por completar | — | 0 | — | — |

Duplicar las filas por intento o reparación. Una tarea bloqueada tiene cero intentos ejecutados y duración inaplicable. Para cada evento anotar su causa y distinguir intento original, retry automático y Repair run. Registrar la duración total de la UI y los tiempos separados de la prueba y la recuperación. La duración global de un run reparado puede incluir la espera humana hasta la última reparación.

| Capa | Antes y después · tablas y filas | Acciones por pasada | Huella observada por pasada | Versión y última operación | Controles y errores |
|---|---|---|---|---|---|
| Bronze | Por completar | — | — | — | — |
| Silver | Por completar | — | — | — | — |
| Reconciliation | Por completar | — | — | — | — |
| Gold | Por completar | — | — | — | — |
| Validación independiente | Por completar | — | — | — | — |

Para cada incidente conservar código y mensaje depurado, tarea, momento, causa comprobada, impacto, corrección y criterio de reanudación. Ante cambios de datos o de historial, revisar el origen y frenar la ejecución. Una reparación del Job principal requiere diagnóstico y autorización propios. Un error de cuota se documenta con el límite comunicado y la disponibilidad futura. El historial de Lakeflow conserva hasta 60 días según [Monitor job runs](https://docs.databricks.com/aws/en/jobs/monitor).

Para auditar el corte de E06, consultar el [registro de ejecución y recuperación](orchestration_review_06.md). Usar las tablas de esta sección únicamente para registrar evidencia nueva.
