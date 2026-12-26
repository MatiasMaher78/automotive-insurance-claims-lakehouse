# Entregable 03 · Revisión técnica de Silver y calidad de datos

**PASS · Silver y Data Quality.** ChatGPT Web aprobó el Entregable 03 a partir de la ejecución real en Databricks Free Edition con Serverless y Unity Catalog. Este cierre recoge los resultados comunicados por el responsable del proyecto. La revisión local posterior se limitó a documentación, setup y pruebas de regresión.

## Evidencias de ejecución en Databricks

| Control | Resultado comunicado |
|---|---|
| Destino | 10 tablas Delta administradas en `automotive_insurance.silver` |
| Volumen y esquema | 73.434 filas, 55 columnas de negocio más tres metadatos por tabla |
| Calidad | 60 controles críticos reportados con cero incumplimientos, 10 relaciones verificadas |
| Conservación | 0 pérdidas de registros y 0 diferencias frente a la proyección tipada esperada |
| Integridad | 0 claves primarias nulas o duplicadas y 0 referencias huérfanas |
| Procedencia | 0 errores de metadatos |
| Historial | Las diez tablas Silver conservan la versión Delta 0 y la última operación `CREATE TABLE AS SELECT` |

Los 60 controles críticos son la cifra comunicada para Databricks. Se distinguen de las 16 pruebas Python locales de la [sección 5](#5-pruebas-locales-y-alcance-de-la-evidencia). El contrato detallado de las diez tablas está en la [matriz de 55 columnas](silver_contract_03.md).

### Acciones observadas

| Ejecución | Evidencia real |
|---|---|
| 04 · primera pasada tras resolver el incidente | `CREATED 10 SKIPPED 0` |
| 04 · segunda pasada | `CREATED 0 SKIPPED 10` |
| Idempotencia | `SILVER_IDEMPOTENCY_OK 10 SKIPPED \| 0 cambios de versión` |
| 05 · comparación independiente | `SILVER_OK 10 MANAGED DELTA \| 73434 filas \| 0 diferencias` |
| 05 · cierre de solo lectura | `SILVER_VALIDATION_OK 10 VALIDATED` |

### Identidad de las instantáneas

Cada huella se mantuvo igual en las dos pasadas de 04 y en la validación de 05. La referencia de Bronze coincide con el [cierre E02](../reports/bronze_validation_02.md). El control de contenido compara la proyección con Silver mediante `exceptAll` en ambos sentidos, conservando multiplicidad y metadatos.

```text
E02_FINGERPRINT = 0585838822ce5f8237aa742cfc725db895b02dc5f338636bcb84fb3b84174b22
E03_FINGERPRINT = 091a01771d3820116a31b75086b0535b173aa88cdeac75a6a5a53f695f1b7bf1
```

### Incidente de configuración resuelto

El primer intento remoto se detuvo con `SCHEMA_NOT_FOUND` porque faltaba `automotive_insurance.silver`. El responsable creó el esquema manualmente y luego completó ambas pasadas y la validación. El DDL que resolvió el incidente se conserva en [03_silver_setup.sql](../notebooks/03_silver_setup.sql) para que un entorno nuevo pueda reproducir el prerrequisito.

```sql
CREATE SCHEMA IF NOT EXISTS automotive_insurance.silver;
```

El nuevo archivo contiene únicamente ese DDL y comentarios de notebook. Su comprobación local fue estática. La evidencia de ejecución remota corresponde a la sentencia manual y a los notebooks validados.

## 1. Continuidad y alcance de Git

El punto de partida fue el commit Bronze `c9b133f` en `main`. El preflight revisó los doce archivos de E02, incluida la [bitácora de Bronze](../reports/bronze_validation_02.md). Se conservaron los notebooks validados. Silver reutiliza las definiciones de [00_bronze_contract](../notebooks/00_bronze_contract.py) en modo de lectura.

La selección para el cierre incluye el setup separado, los cuatro notebooks Silver, el contrato, este informe, las pruebas y los tres documentos de continuidad. Los datos preparados, archivos originales, perfiles JSON y el paquete de revisión permanecen locales. La evidencia comunicada registra huellas de los snapshots y excluye identificadores internos de Delta.

## 2. Entrada confiable y conservación

Bronze es de solo lectura. El catálogo es `automotive_insurance`. Se consultan las diez tablas por nombre de tres partes en `bronze`. La fuente aprobada contiene los siguientes volúmenes.

| Tabla | Filas validadas en Silver | Columnas de negocio |
|---|---:|---:|
| `policy_categories` | 1 | 2 |
| `policy_plans` | 5 | 5 |
| `policies` | 2.667 | 7 |
| `vehicles` | 3.000 | 6 |
| `invoices` | 33.078 | 6 |
| `payments` | 30.408 | 5 |
| `commissions` | 2.667 | 7 |
| `claims` | 650 | 6 |
| `claim_assessments` | 650 | 6 |
| `claim_payments` | 308 | 5 |
| **Total** | **73.434** | **55** |

La referencia de identidad de Bronze está en la sección de evidencias de ejecución.

El contrato usa el mismo JSON con claves ordenadas de E02. Para cada tabla combina la identidad Delta leída con `DESCRIBE DETAIL`, la versión y operación de `DESCRIBE HISTORY` y un conteo real acotado a esperado + 1 para detectar excesos. Se exige tipo MANAGED y proveedor Delta. Un objeto distinto con columnas idénticas cambia la huella. Se controla la identidad al comenzar, antes de la fase de publicación y al terminar cada pasada. Una versión nueva, incluso de mantenimiento, obliga a revisar y volver a aprobar el origen.

La huella de E02 acredita la identidad y el estado de las tablas. Para comprobar además los valores sin depender de Landing, se generó una segunda referencia por tabla sobre los CSV verificados contra los SHA-256 de E01. Se ordenan las tuplas completas de textos por orden lexicográfico, se serializan como JSON compacto ASCII conservando duplicados y se calcula SHA-256. La comparación remota repite este algoritmo sobre las columnas de negocio de Bronze con el orden original. Solo se materializa una tabla por vez en el controlador, con límite de filas esperadas + 1. El mayor CSV contiene 33.078 filas y 1.497.985 bytes. Esta técnica acotada es específica de la instantánea actual. Las huellas de contenido, archivo y estado Delta miden propiedades distintas.

La proyección PySpark es uno a uno. Silver conserva las 55 columnas con su nombre original y agrega, por copia, los tres metadatos existentes de cada tabla. Los cambios de representación permitidos se indican en el [contrato](silver_contract_03.md). El código conserva el timestamp de ingesta de Bronze. No agrega una marca temporal variable en cada pasada.

## 3. Matriz de calidad

**ERROR** bloquea el lote antes del primer CTAS cuando se detecta en el control previo. Ante un fallo en la verificación posterior a una creación se interrumpe la secuencia. **WARNING** comunica una desviación descriptiva y **INFO** muestra una medición. En las líneas `ERROR` el número es la cantidad de infracciones o un indicador 0/1 para la huella. Un cero indica que el control bloqueante pasó.

| Control | Método y criterio | Severidad ante incumplimiento |
|---|---|---|
| Contrato y catálogo | 10 tablas administradas Delta, 55 columnas, 10 FK, contrato E02 y huella fijada | ERROR |
| Esquemas | Nombres y tipos en orden exacto, tres columnas técnicas incluidas. Comparación de tipos Spark antes y después | ERROR |
| Completitud | Campos obligatorios, cero NULL, vacíos o solo espacios | ERROR |
| Cast | Formato completo, dominio textual, `try_cast`, calendario y conversión inversa para fechas y enteros | ERROR |
| Dinero | Hasta 16 dígitos enteros y dos fraccionarios. Escala excesiva, desborde o pérdida de precisión bloquean | ERROR |
| PK | `count(*) = count(distinct id tipado)` por tabla. Una PK nula también reduce los valores presentes y únicos | ERROR |
| FK | Diez controles `left_anti` sobre proyecciones de claves tipadas. Cero hijos huérfanos | ERROR |
| Integridad de origen | Digest del multiconjunto de valores crudos coincide con la referencia por tabla | ERROR |
| Conteo | Bronze, proyección y destino coinciden por tabla y total | ERROR |
| Procedencia | Ruta y SHA iguales al contrato, instante presente y único por tabla, nunca futuro | ERROR |
| Destino | Esquema, tipo, historial, conteo y dos `exceptAll` vacíos entre la proyección tipada y Delta, con metadatos | ERROR |
| Estabilidad | Segunda pasada con diez omisiones y estados idénticos, incluyendo identidad y versión | ERROR |
| Volumen y distribución | Conteos por tabla, rutas de acción, versiones, operaciones y huellas agregadas | INFO |
| Cardinalidad y estado de pagos | Registrar los tres hallazgos, con su referencia local de E01 | INFO si coincide, WARNING si varía |

Los avisos descriptivos carecen de poder de veto. Dado que el snapshot también está fijado por contenido, una alteración de datos podría disparar por separado un ERROR de integridad. Las verificaciones de cardinalidad se ejecutan después de superar la barrera técnica. Un error del motor o de permisos interrumpe la ejecución.

### Hallazgos legítimos preservados

La ejecución de Databricks confirmó los tres conteos de E01. Las métricas son descriptivas. Los registros permanecen en Silver con su granularidad original.

| Métrica | Referencia E01 | Observado en Silver | Interpretación |
|---|---:|---:|---|
| `policies_without_vehicle` | 863 | 863 | Pólizas sin vehículo asociado |
| `policies_with_multiple_vehicles` | 825 | 825 | Pólizas con más de un vehículo. Una unión directa podría multiplicar importes |
| `approved_without_payment` | 155 | 155 | Siniestros aprobados sin pago registrado en esta instantánea |

Para estas métricas solo se usaron claves y cardinalidades. La ausencia de pago por sí sola no determina una reserva. El importe aprobado ya refleja la franquicia según E01. Silver mantuvo los importes originales y la franquicia por separado.

## 4. Persistencia, idempotencia y recuperación

El orden de ejecución en [03_silver_quality](../notebooks/03_silver_quality.py) es el siguiente.

1. Comprobar el contrato, el estado de Bronze y los diez DataFrames tipados. Emitir errores de conversión, nulabilidad, PK, conteo, metadatos, contenido y FK. Un fallo estructural aborta en el acto. El resto de los errores se acumula hasta la barrera global.
2. Revisar **todos** los destinos visibles. Un esquema, proveedor, procedencia o contenido incompatible detiene el flujo antes de publicar cualquier tabla pendiente. `SILVER_PREFLIGHT` informa las existentes y las ausentes. Se necesita visibilidad completa del esquema para una decisión segura.
3. Omitir las equivalentes y crear las faltantes mediante una vista local de nombre único y CTAS exclusivo. La vista se libera al terminar cada operación. Un conflicto de creación se propaga. Se valida cada tabla nueva antes de continuar. Se conserva la decisión de Bronze de evitar la ruta `errorifexists` de Spark Connect.
4. Repetir la rutina con el mismo contrato. El segundo recorrido exige diez `SKIPPED` y compara los diez resúmenes completos. Cada huella `E03_FINGERPRINT` representa filas, identidad, versión y operación de Silver. Es distinta en propósito de la huella de Bronze.
5. El notebook 05 vuelve a proyectar Bronze y contrasta cada destino en modo de lectura. Si falta una tabla, informa el conjunto faltante y falla.

**Recuperación parcial.** Cada CTAS es una operación individual. Durante un corte pueden quedar publicadas algunas tablas. El conjunto solo se considera completo con diez tablas validadas. Detener otros escritores, registrar las acciones previas y ejecutar 05 para diagnosticar. Ante equivalencia de las presentes y tablas faltantes, resolver la causa operativa y volver a correr 04. La nueva primera pasada omite las válidas y crea solo las ausentes. Un conflicto de datos, versión de origen o esquema requiere revisión manual. Mantener las tablas existentes y conservar el mensaje de error.

**Límite de concurrencia.** Se requiere una ventana con Bronze estable y un solo escritor Silver. Los controles de versión detectan cambios observables entre consultas. Las diez escrituras individuales pueden ser visibles por separado. No consumir Silver hasta obtener la aceptación de 05. Se consulta el estado actual de Bronze y se exige la versión 0 original mediante la huella. Así se evita depender del plazo de [retención de time travel en Databricks](https://docs.databricks.com/aws/en/tables/history).

## 5. Pruebas locales y alcance de la evidencia

Desde la raíz del proyecto, con Python estándar, se ejecutó:

```powershell
python -B -m unittest discover -s tests -p test_silver.py -v
```

**Resultado observado: 16 de 16 correctas.** La prueba de integración local leyó el informe E01 y los diez CSV preparados con sus huellas, cabeceras, filas y valores. Las otras quince pruebas usan expresiones escalares de referencia, estructuras Python o dobles de prueba. El motor PySpark y el catálogo Delta se simulan. Los artefactos preparados se mantienen en local, por lo que en una copia sin el informe JSON esa prueba de integración se omite explícitamente.

| Evidencia local | Cobertura |
|---|---|
| Contrato | Totales, tipos, padres, SHA-256 del manifiesto y de cada CSV, cabeceras y huellas normalizadas |
| Conversiones | Fecha bisiesta, calendario inválido, enteros, desborde, dominios, DECIMAL exacto, escala excesiva y notación exponencial |
| Calidad | Nulos, blancos, duplicados, huérfanos simulados, procedencia, pérdida de filas y severidades |
| Comparación | Huella sensible a identidad y versión, multiplicidad, conflicto de esquema o contenido |
| Publicación simulada | Bloqueo antes de CTAS, conflicto en la última tabla, reanudación tras tres creaciones, idempotencia y validación incompleta de solo lectura |

Las [pruebas locales](../tests/test_silver.py) verifican el contrato y el flujo de decisiones en Python. Los resultados de Spark Connect, Unity Catalog y Delta se acreditan con las evidencias remotas de la primera sección. La revisión del nuevo setup se hizo mediante lectura y comparación literal del DDL, separada de las 16 pruebas.

## 6. Reproducción en un entorno autorizado

Estas instrucciones documentan la secuencia para un entorno que ya cuente con el snapshot Bronze aprobado. El cierre se basa en las evidencias registradas al inicio de este informe.

1. Elegir una ventana sin otros escritores ni mantenimiento. Confirmar `USE CATALOG`, `USE SCHEMA` y `SELECT` sobre las diez Bronze, acceso al detalle e historial y permisos de creación y consulta de tablas en Silver. Si falta el esquema, un usuario con permiso `CREATE SCHEMA` debe ejecutar [03_silver_setup.sql](../notebooks/03_silver_setup.sql) antes de 04. Confirmar que `automotive_insurance.silver` aparece en Catalog Explorer. Detenerse si falta autorización. Esta etapa lee Bronze directamente.

2. En **Workspace → Import → File**, colocar estos cinco notebooks en la misma carpeta. Usar el contrato de Bronze ya validado o importar su fuente actual. Confirmar nombres base sin extensión visible y elegir **Serverless**. Los tres primeros solo definen funciones y constantes. Los ejecutables los incluyen en celdas `%run` separadas.

   - [00_bronze_contract.py](../notebooks/00_bronze_contract.py)
   - [03_silver_contract.py](../notebooks/03_silver_contract.py)
   - [03_silver_quality.py](../notebooks/03_silver_quality.py)
   - [04_silver_ingestion.py](../notebooks/04_silver_ingestion.py)
   - [05_silver_validation.py](../notebooks/05_silver_validation.py)

3. En 04 elegir **Run All** una vez y comprobar el `E02_FINGERPRINT` de la sección de evidencias. Cada pasada debe terminar con `PREFLIGHT_OK`, el resumen de destinos, diez acciones de tabla y `SILVER_OK`. Con el esquema inicialmente vacío se esperan `CREATED 10 SKIPPED 0` en la primera pasada y `CREATED 0 SKIPPED 10` en la segunda. Confirmar `SILVER_IDEMPOTENCY_OK` y que las dos huellas `E03_FINGERPRINT` coincidan. Una recuperación puede dar un primer resumen mixto.
4. En 05 elegir **Run All** para validar en modo de solo lectura. Comprobar `SILVER_VALIDATION_OK 10 VALIDATED` y `SILVER_OK` con 73.434 filas. Comparar la huella de cada capa con las de ambas pasadas de 04 y con las referencias aprobadas. Revisar también los tres hallazgos descriptivos y las versiones por tabla.

5. Conservar los resultados depurados de las dos pasadas y de 05, incluso los impresos antes de un eventual error. Compartir las huellas, estado de controles, conteos por tabla, acciones, versiones, últimas operaciones, valores de los tres hallazgos y cualquier WARNING. Ante un ERROR, detenerse en esa celda y remitir notebook, celda, código y mensaje depurados. Omitir rutas privadas, credenciales, IDs de objetos y registros individuales.

## 7. Semántica financiera pendiente

La moneda de los importes y la unidad de `commissions.rate` siguen pendientes de confirmación. La tasa se conserva como entero de origen. Los doce campos monetarios usan `DECIMAL(18,2)`. El PASS acredita la conservación y la calidad técnica de la instantánea. La interpretación financiera queda abierta.

Si aumenta el volumen, reevaluar el límite de memoria del cliente para la huella de filas. Si cambia la identidad o la versión de Bronze, detener la carga y someter la nueva instantánea a revisión.
