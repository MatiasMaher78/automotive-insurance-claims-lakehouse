# Entregable 02 · Evidencia de Unity Catalog y Bronze

**PASS · Entregable 02 cerrado.** En Databricks se validaron 10 tablas Delta administradas con 73.434 filas. La segunda pasada omitió las diez tablas y mantuvo todas las versiones en 0. La validación independiente confirmó el contenido del snapshot.

## Ejecución real en Databricks

El responsable del proyecto aportó los resultados del workspace tras la corrección y comunicó la evaluación favorable de ChatGPT Web. Las métricas de esta sección corresponden a esa ejecución remota. Los ensayos locales se detallan por separado.

| Control | Evidencia confirmada |
|---|---|
| Unity Catalog | Catálogo `automotive_insurance`, esquemas `landing` y `bronze`, volumen administrado `automotive_insurance.landing.insurance_source` |
| Entrada | 10 CSV verificados por SHA-256, 55 columnas de origen en total y 73.434 registros |
| Destino | 10 tablas Delta administradas en `automotive_insurance.bronze` con 73.434 registros |
| Contenido y claves | 0 diferencias CSV frente a Delta, 0 claves primarias duplicadas |
| Segunda pasada de ingesta | `CREATED 0 SKIPPED 10` |
| Idempotencia | `IDEMPOTENCY_OK 10 SKIPPED \| 0 cambios de versión` |
| Historial | Las diez tablas conservan la versión 0. Última operación en cada una: `CREATE TABLE AS SELECT` |
| Validación independiente | [02_bronze_validation](../notebooks/02_bronze_validation.py) devolvió `SNAPSHOT_OK` |

### Huella y límite de la evidencia

La segunda pasada de [01_bronze_ingestion](../notebooks/01_bronze_ingestion.py) y la validación independiente de 02 produjeron el mismo valor de `E02_FINGERPRINT`.

```text
0585838822ce5f8237aa742cfc725db895b02dc5f338636bcb84fb3b84174b22
```

El [contrato](../notebooks/00_bronze_contract.py) calcula esta huella sobre el resumen por tabla de identidad Delta, versión, última operación y filas. La igualdad de los datos de negocio se comprueba por separado mediante `exceptAll` en ambos sentidos, con multiplicidad.

**Faltante documental.** De la primera pasada exitosa posterior a la corrección faltan la salida completa, el resumen de acciones y su huella. Solo se dispone de dos huellas observadas. El resultado `IDEMPOTENCY_OK` acredita que el notebook comparó internamente los resultados de ambas pasadas y comprobó las diez omisiones de la segunda. El historial en versión 0 y `SNAPSHOT_OK` completan la evidencia de aceptación. Una ejecución posterior sobre tablas ya creadas produciría evidencia nueva y no reconstruiría el registro original.

## Incidente de Serverless y corrección

**Evidencia remota aportada por el usuario.** Unity Catalog y el volumen administrado están operativos. Se observaron `FILES_OK 10`, `COLUMNAS 55`, 73.434 registros de origen y los diez SHA-256 validados. En el intento previo a la corrección, el cliente Spark Connect lanzó `[UNSUPPORTED_OPERATION] errorifexists is not supported.` en `pyspark/sql/connect/plan.py`, clase `WriteOperation`. La consulta posterior `SHOW TABLES IN automotive_insurance.bronze;` devolvió **0 filas**. Ese resultado corresponde al intento fallido anterior a CTAS. La ejecución corregida creó las tablas administradas y superó la validación.

**Causa y resolución mediante CTAS.** La celda 3 de [01_bronze_ingestion](../notebooks/01_bronze_ingestion.py) pasaba explícitamente `mode("errorifexists")` a `saveAsTable`. El rechazo ocurrió al construir la operación de escritura. La corrección utiliza el DataFrame Bronze ya verificado con sus tres metadatos, registra una vista temporal local con nombre único mediante `createTempView` y ejecuta `CREATE TABLE <destino> USING DELTA AS SELECT * FROM <vista>`. La sentencia conserva el nombre de tres partes y deja a Unity Catalog gestionar el almacenamiento.

La exclusividad se decide al ejecutar el DDL. Si aparece una tabla después de la comprobación inicial, el conflicto se propaga y bloquea la pasada. `finally` libera la vista registrada por esa llamada. Si el registro de la vista falla, el bloque de limpieza queda fuera de esa ruta. El flujo registra `CREATED` tras ejecutar el DDL y valida la tabla. Las tablas ya equivalentes siguen la ruta `SKIPPED`. Se mantienen las comprobaciones del contrato compartido, incluida la equivalencia con multiplicidad, los metadatos y el historial.

En la ejecución posterior, el historial Delta registró CTAS en las diez tablas. La segunda pasada omitió las diez escrituras.

## Regresión local con Spark y catálogo simulados

Desde la raíz del proyecto se ejecutó `python -B -m unittest discover -s tests -p test_bronze_ingestion.py -v`. Las [cuatro pruebas](../tests/test_bronze_ingestion.py) pasaron con la biblioteca estándar. Se ejecutó la celda 3 real con Spark y el catálogo simulados. El alcance de estas pruebas es el flujo de Python y la sentencia emitida.

| Caso | Resultado local observado |
|---|---|
| Destino vacío y segunda pasada equivalente | Diez CTAS exclusivos con sus vistas y metadatos, diez validaciones por pasada y cero escrituras adicionales |
| Creación concurrente | El error simulado de tabla existente se propagó, se liberó la vista y se detuvo la carga |
| Colisión al registrar la vista | Se conservó la vista ajena y se bloqueó el SQL |
| Conflicto de esquema en la última tabla | El preflight bloqueó todas las creaciones |

Referencias técnicas: [CREATE TABLE en Databricks](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-table-using) y [createTempView en PySpark](https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.createTempView.html).

## Evidencia del preflight local anterior a la ingesta

Se leyeron íntegramente README.md, PROJECT_MEMORY.md y CHATGPT_PROJECT_CONTEXT.md, el contrato de `prepare_auto.py` y el informe local del Entregable 01 (`reports/insurance_v2_100k.json`). La revisión se limitó a los diez archivos preparados de Insurance Sample Database v2 100K Auto. El ZIP original y los históricos quedan fuera del flujo.

- Antes de preparar los notebooks, `git status --short --branch` indicó que la carpeta del proyecto carecía de repositorio. La inicialización de Git corresponde al cierre documental posterior.
- Durante el preflight local se revisó el código sin conexión directa al workspace. La ejecución real se realizó desde Databricks y el usuario comunicó los resultados que encabezan este informe.
- El SHA-256 del JSON de referencia es `c69d636ed6cc99d964659376c4f63f1031ce46c457bae4e7bb90299c88e3dbd1`. La siguiente tabla registra mediciones independientes sobre los CSV. Se comprobaron cabeceras ordenadas frente a `output_tables.schema` y `COLUMNS`, longitud en bytes, SHA-256, filas, ancho por fila y claves `id` numéricas únicas y presentes. Se recorrieron las diez FK del informe en el subconjunto preparado.

| CSV | Filas | Columnas | Bytes | SHA-256 local, igual al informe |
|---|---:|---:|---:|---|
| policy_categories.csv | 1 | 2 | 15 | `7d4d8495ded7ea1c95bd907ccc628bdbaf27d4e1a8e8262c76ad036975c3a500` |
| policy_plans.csv | 5 | 5 | 173 | `289ba1fa1b4e1f0a0892b4ff6d7023bad50308be20eb1202a702a9e0182ddca1` |
| policies.csv | 2.667 | 7 | 126.489 | `a38118d3d241d7e1d93b9d7bf2c73276775b5f74cc18dd7ab5db038031ff5986` |
| vehicles.csv | 3.000 | 6 | 109.762 | `7061b3bb7e61f22763a1a2de5b9ad229c5ec6750be4ebe3f8ec60f0c21981f0e` |
| invoices.csv | 33.078 | 6 | 1.497.985 | `0e8213d8017dc13c108d876ccf4e7e2aab2bcfb50c418b9ecd6828335f1415c5` |
| payments.csv | 30.408 | 5 | 1.152.120 | `c0ef899344cd8df0e4c095bd73b7fec57141631d6866dce5a6bd6750a07e584b` |
| commissions.csv | 2.667 | 7 | 106.102 | `5d3d2ceaf7e87ab723df54b30ec4452c2098ff282d7ff57be5aef8adb54e5149` |
| claims.csv | 650 | 6 | 29.339 | `4dcf36e7bef23e947e5a5671abe0e8659f386fae79808c495ae1bf011744d58a` |
| claim_assessments.csv | 650 | 6 | 23.560 | `3d4e33e451fff9a93330611ae19b7e3c23e0a6a89b17cf8826d31039bc6b932b` |
| claim_payments.csv | 308 | 5 | 11.154 | `74702d4a4142997e06b53a3ea29efaa45ec81dfe5465855bc72107b0a703dfe1` |

**Resultado local**. Diez nombres exactos, 55 columnas distribuidas entre los archivos, 73.434 registros, 3.056.699 bytes. Cero campos vacíos, claves duplicadas, huérfanos o diferencias de huella. Los campos de los diez archivos se leen como texto en Bronze. El contrato incorpora los nombres y el orden de las columnas, los tamaños, las huellas y las cantidades. Los tipos de negocio del Entregable 01 se mantienen como referencia.

## Pruebas locales del código

Python estándar compiló los tres notebooks Python por archivo y por celda. Se verificó que los dos consumidores referencien el contrato incluido, que el SQL tenga seis celdas y que el manifiesto incorporado coincida con el JSON.

Se ejercitaron las funciones de lectura con los diez archivos reales hasta el punto de integración con Spark. Se probaron dos listados de carpeta incorrectos y cuatro discrepancias por tabla, alterando en memoria el tamaño esperado, SHA-256, cabecera o conteo. Los 42 casos quedaron bloqueados. Una simulación de las decisiones de ingesta con objetos de prueba solicitó diez creaciones y después diez omisiones. Se simuló además una primera tabla ausente y un conflicto en la última. La función se detuvo antes de solicitar escrituras.

Los ensayos locales cubren Python y el flujo de decisiones. Los resultados de Unity Catalog, Serverless y Delta provienen de la ejecución en Databricks documentada al inicio.

## Procedimiento inicial de referencia para un workspace vacío

1. En **Workspace**, crear una carpeta para estos cuatro notebooks. En su menú **Import → File** importar los [cuatro archivos fuente](../notebooks/) en esa misma carpeta. Conservar los nombres base, sin extensión visible en los nombres de los notebooks. Confirmar que el archivo SQL se abrió como notebook SQL y los tres `.py` como notebooks Python. Elegir **Serverless** en los notebooks ejecutables. El notebook `00_bronze_contract` se incluye mediante `%run`.
2. En [00_unity_catalog_setup](../notebooks/00_unity_catalog_setup.sql), ejecutar la primera celda por separado. Si falla la creación del catálogo, detenerse y devolver el código y mensaje sanitizados. Si está permitido, ejecutar `SHOW CATALOGS;` y comunicar únicamente el nombre de un catálogo autorizado para este proyecto. Antes de continuar habrá que ajustar el SQL y la constante `CATALOG` del contrato.
3. Si la primera celda funciona, ejecutar las demás en orden. La consulta final debe devolver una fila con `automotive_insurance`, `landing`, `insurance_source`, `MANAGED` y `bronze_ready = true`. Ante cualquier error, detenerse en esa celda.
4. En **Catalog → automotive_insurance → landing → Volumes → insurance_source**, seleccionar **Create directory** y crear `insurance_v2_100k_auto` si falta. Abrir esa carpeta. Usar **Upload files to a volume** y seleccionar únicamente los diez CSV individuales de `data/prepared/insurance_v2_100k_auto/`. Confirmar el destino exacto `/Volumes/automotive_insurance/landing/insurance_source/insurance_v2_100k_auto/`. Si ya están los diez archivos, pasar a la verificación. Si hay diferencias, detenerse y registrar los nombres afectados. Evitar reemplazar archivos o iniciar cargas concurrentes.
5. Ejecutar **Run All** una vez en [01_bronze_ingestion](../notebooks/01_bronze_ingestion.py). Cada pasada vuelve a leer los archivos y comprueba las tablas existentes. Guardar las acciones por tabla y la huella de la primera pasada. Verificar que la segunda termine con `CREATED 0 SKIPPED 10` e `IDEMPOTENCY_OK`.
6. Ejecutar **Run All** en [02_bronze_validation](../notebooks/02_bronze_validation.py). Verificar `SNAPSHOT_OK`, 73.434 filas y la coincidencia de las huellas guardadas para esa reproducción.
7. Para documentar una reproducción, conservar los resultados por tabla, las versiones y las huellas de cada pasada y de la validación. Omitir credenciales, URLs privadas del workspace y ubicaciones físicas.

## Conservación de las evidencias

Para una nueva ejecución, guardar los dos resúmenes de 01 y el de 02 junto con sus huellas. Las instrucciones anteriores describen la reproducción en un workspace vacío. El cierre actual se basa en los resultados observados en el workspace del proyecto.

## Comportamiento ante fallos y alcance

El [contrato compartido](../notebooks/00_bronze_contract.py) valida primero todos los archivos. Ante un CSV inválido o un conflicto con una tabla existente, 01 interrumpe la pasada antes de crear tablas. El lote queda fijado en memoria tras cotejar la lectura de PySpark con los bytes verificados. Esta decisión se limita al tamaño del snapshot actual, con un máximo de 33.078 filas por archivo.

Cada tabla se crea individualmente mediante `CREATE TABLE … USING DELTA AS SELECT`. Una interrupción durante la creación puede dejar un subconjunto de tablas válidas. Resolver la causa y volver a ejecutar 01 permite comprobarlas y crear las ausentes. Una tabla incompatible exige revisión manual. La huella de ejecución resume las identidades Delta, versiones, operaciones y conteos tras validar el contenido. El historial debe mantenerse estable durante la prueba. Una operación externa de mantenimiento también puede cambiar la versión y exige revisar el historial.

El informe previo conserva la integridad referencial y las reglas de negocio. Se mantienen las 863 pólizas sin vehículo y las 825 con varios, los 155 siniestros aprobados sin pago y la franquicia separada del aprobado. Los 308 pagos coinciden con el importe aprobado. Bronze preserva esos valores y relaciones.

Referencias operativas de Databricks: [almacenamiento predeterminado](https://docs.databricks.com/aws/en/storage/default-storage), [archivos en volúmenes](https://docs.databricks.com/aws/en/volumes/volume-files), [ejecución compartida con %run](https://docs.databricks.com/aws/en/notebooks/notebook-workflows) y [limitaciones de Serverless](https://docs.databricks.com/aws/en/compute/serverless/limitations).
