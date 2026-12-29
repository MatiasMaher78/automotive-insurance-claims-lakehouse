# Memoria del proyecto · E08 · Cierre del portfolio

## Decisión vigente

**E07 y E08 PASS.** ChatGPT Web aprobó la revisión técnica y documental de E08. La entrega incluye la [portada](README.md), la [arquitectura y los dos diagramas](docs/architecture_08.md), la [revisión de publicación](docs/publication_review_08.md) y el [informe de cierre](docs/portfolio_review_08.md). La portada usa el caso de siniestros aprobados sin pago para explicar cómo se preserva el grano de cada movimiento. Los documentos E01–E06 conservan la evidencia técnica y las reglas originales.

Se mantuvo la categoría Auto completa, incluido Motorcycle. El snapshot declara moneda sin especificar y carece de identidad evaluable de agente. Copyright © 2026 Matías Maher. El código, los diagramas y la documentación propios se distribuyen bajo la [licencia MIT](LICENSE). La revisión de privacidad conserva la advertencia sobre autoría visible, historial local privado y logs de Actions. El ZIP de evaluación excluye datos, credenciales, registros y el directorio Git.

**Estado operativo.** Se incorporó `LICENSE` a la lista de rutas exactas y se extendió la prueba de privacidad. La suite portable local mantuvo sus 119 casos y el control del árbol candidato revisó 57 archivos con cero alertas. Se cotejaron historial, índice, Jobs, notebooks y huellas contra la evidencia aprobada. El repositorio continúa privado con diez archivos preparados. Se requiere autorización para crear el commit, hacer push o cambiar la visibilidad.

## Cierre de E07 · PASS

El commit `332b019` de `main` activó [CI](.github/workflows/ci.yml) en GitHub Actions mediante `push`. El Job `checks` terminó en `success` con Ubuntu 24.04 y Python 3.13.4. ChatGPT Web verificó independientemente los logs y aprobó el cierre. Pasaron **119 pruebas en 0,92 s**, se auditaron **53 archivos con cero alertas** y los diez pasos del historial finalizaron correctamente. El tiempo corresponde a pytest.

El [informe E07](docs/testing_review_07.md) conserva la suite de origen de 85 pruebas, los 84 casos heredados portables y los 35 adicionales. Silver mantiene su control con datos preparados como ejecución separada. El repositorio sigue privado. El proyecto conserva cuatro huellas aprobadas en [E06](docs/orchestration_review_06.md) y la observación sobre el retry del ensayo aislado.

## Decisiones de testing y reproducibilidad

Partimos de `main` en `9ebe403`, cierre de E06. Las **85 pruebas originales** se ejecutaron juntas y pasaron en 4,48 s. Se trasladó el método de integración con los diez CSV a [check_silver_snapshot.py](tests/check_silver_snapshot.py). Esta selección por archivo permite que CI recoja cada caso portable y que la invocación explícita de Silver exija todos los insumos. Se comparten los mismos validadores de Silver en ambas suites.

El [informe E07](docs/testing_review_07.md) registra **119 pruebas portables** (84 heredadas y 35 nuevas) aprobadas en una copia limpia con Python 3.13.4, 2,07 s y cero omisiones. El caso de Silver pasó por separado en 2,82 s y finalizaron los contrastes locales de E04 y E05. Los datos del corte y las evidencias depuradas del run E06 siguen en la copia privada.

Se fijaron dependencias y SHA-256 en [requirements-test.txt](requirements-test.txt). El [workflow de CI](.github/workflows/ci.yml) usa `contents: read` y las acciones oficiales ancladas por commit. El bloque literal de instalación conserva exactamente el comando original. Las alertas preliminares del detector sobre sitios públicos de documentación se resolvieron acotando las excepciones. El control de rutas considera también archivos versionados que podrían haber sido forzados en Git.

## Integridad al cierre de E07

Se contrastaron contra `9ebe403` los notebooks, Jobs, el cotejador y los informes anteriores. Los cuatro valores documentados coinciden con las referencias de E06. Se corrigieron los correos de autoría y confirmación de la historia local con el alias `noreply` autorizado antes del primer envío de `main` al repositorio privado. La publicación inicial de E07 permitió validar el workflow real. La actualización de las capas en Databricks permanece bajo control manual.

# Memoria del proyecto · Entregable 06 · PASS

## Cierre de la orquestación

ChatGPT Web aprobó E06 a partir de las evidencias reales de Databricks, la recuperación selectiva y el inventario independiente. El Job `automotive_insurance_lakehouse` se ejecutó bajo demanda con Serverless, tareas secuenciales y máximo de una ejecución simultánea. Las cinco tareas terminaron con éxito en **18m 57s** de duración global. Los tiempos individuales y el detalle de las pasadas están en el [informe de cierre](docs/orchestration_review_06.md).

Los cinco archivos de `reports/e06/principal/` se cotejaron con [check_evidence.py](jobs/check_evidence.py). Las cinco marcas `OUTPUT_MATCH` confirmaron las cuatro huellas aprobadas. Hubo cero altas, 62 omisiones en dos pasadas y una validación independiente sobre las ocho tablas Gold. El inventario real confirmó 31 resultados `OK` en objetos Managed Delta, con 73.434 filas en Bronze, 73.434 en Silver, 36.395 en Reconciliation y 71.060 en Gold. Total físico único de 254.323 filas. Las salidas completas se conservan fuera del historial Git.

## Recuperación y observación de retries

El laboratorio remoto `automotive_insurance_recovery_test` provocó `E06_INTENTIONAL_FAILURE`. Se observaron dos intentos fallidos de `controlled_failure`, uno inicial y un retry automático. `downstream_validation` quedó bloqueada por dependencia. El fallo se registró a 1m 26s. Con `inject_failure=false`, `Repair run` ejecutó las tareas segunda y tercera, conservó el éxito inicial de `start` y terminó en `Succeeded` con 1m 42s acumulados y cero filas escritas.

La plantilla `automotive_insurance_recovery_lab` prevé cero reintentos en los tres nodos. El origen de la discrepancia sigue sin determinar. En el principal se previeron cero retries para las cuatro ingestas y uno posible en `final_validation`. El número efectivo de intentos del principal queda sin verificar. Las pasadas internas se conservan como control de idempotencia. Las 23 pruebas locales específicas corresponden al informe previo.

# Memoria del proyecto · Entregable 05 · PASS

## Decisión de cierre de Gold

ChatGPT Web aprobó Gold & Dimensional Modeling tras examinar las evidencias reales de Databricks y los siete CSV de `12_gold_analytics`. El modelo parte del cierre financiero en `ffe431e`. En `automotive_insurance.gold` se validaron tres dimensiones con 3.949 filas y cinco hechos con 67.111 filas. Las ocho tablas Managed Delta suman 71.060 filas. Los diez roles temporales cubren del 2023-01-01 al 2026-06-30 y se conservaron las siete sumas financieras.

El notebook 10 creó ocho destinos en la primera pasada y omitió los ocho en la segunda. Se registró `E05_IDEMPOTENCY_OK 8 SKIPPED | 0 cambios de versión`. El notebook 11 confirmó `E05_VALIDATION_OK 8 VALIDATED`. Cada tabla conservó la versión Delta 0.

```text
E05_FINGERPRINT = 31a7b0adc8cd8e432a32c6cd87461f8c8ae584985618ebf2bb850f49a69d5395
```

## Decisiones de medición

- El [contrato dimensional](docs/gold_contract_05.md) conserva el grano de los documentos y los movimientos. La tasa por cantidad se calcula sobre 33.078 facturas emitidas. Las 30.408 con cobro completo representan el 91,9282 %. Las 2.670 sin pago requieren datos de corte y vencimiento para evaluar mora.
- De 650 siniestros, 463 están aprobados, 113 denegados y 74 en revisión. Los 155 aprobados sin pago se distinguen de las 121 liquidaciones en cero incluidas en los 308 movimientos.
- Las 2.667 comisiones comprenden 2.457 pagadas y 210 pendientes. La moneda sigue abierta y la identidad del agente queda sin evaluar.

El [informe de cierre E05](docs/gold_review_05.md) conserva los resultados de las siete consultas, los 15 KPI cubiertos y la evidencia local previa de 22 pruebas Gold dentro de 62 totales. El cierre se documentó con los resultados aportados y la revisión estática de los archivos.

# Memoria del proyecto · Entregable 04 · PASS

## Cierre de la conciliación financiera

ChatGPT Web aprobó las evidencias reales de Databricks aportadas por el responsable. Sobre la selección Silver de `0fccff0`, el esquema `automotive_insurance.reconciliation` recibió tres tablas administradas Delta. Se conciliaron 33.078 facturas, 650 siniestros y 2.667 comisiones. Las siete sumas coinciden con Silver. Las diez relaciones pasaron sin huérfanos. Los controles financieros y temporales comunicados reportaron cero advertencias.

La primera pasada creó las tres tablas. La segunda las omitió sin cambios de versión. El notebook 08 validó los tres resultados en modo de lectura. Las tablas conservaron versión 0 y `CREATE TABLE AS SELECT` como última operación. Las huellas de Silver y de conciliación se mantuvieron estables en ambas pasadas y en 08. El [informe de cierre E04](docs/financial_review_04.md) contiene los valores, estados y límites de la evidencia.

## Reglas preservadas

- Se agregaron cobros por factura e indemnizaciones por siniestro antes de unirlos. Los 155 aprobados sin pago incluyen 47 con aprobación cero. Otros 121 tienen un movimiento por importe cero. Los 308 pagos coincidentes se cotejaron directamente con el aprobado. La franquicia ya está contemplada.
- La tasa de `commissions.rate` expresa puntos porcentuales aplicados al cobro vinculado en este conjunto sintético. Al redondear el cálculo individual a escala dos cambió el valor numérico en 1.694 casos. El indicador `COMMISSION_SCALE_CHANGED` describe ese cambio. Los 2.667 importes registrados coincidieron con el valor esperado.
- Se mantiene la moneda sin especificar. La verificación de identidad del agente queda fuera de la evidencia disponible para las 2.667 comisiones. El [contrato](docs/financial_contract_04.md) distingue las reglas del proveedor y las decisiones del proyecto.

## Evidencia local de E04

Las 20 pruebas locales se dividen en trece casos sintéticos de reglas financieras y siete pruebas con dobles de publicación. El cotejo adicional con los archivos preparados de E01 sirvió como referencia de cardinalidad, importes y sensibilidad al redondeo. La evidencia de Unity Catalog e historial Delta procede del workspace. Se conserva el cierre histórico de Silver a continuación.

# Memoria del proyecto · Entregable 03 · PASS

## Ejecución real y decisión de cierre

El responsable comunicó la aprobación de ChatGPT Web sobre las evidencias de Databricks Free Edition. Silver conservó las 73.434 filas y las 55 columnas de negocio en diez tablas administradas Delta. Los 60 controles críticos reportados y las diez relaciones pasaron. Los conteos, las claves primarias, las referencias, el contenido y los metadatos coincidieron con el contrato.

La primera ejecución encontró `SCHEMA_NOT_FOUND`. Se creó manualmente el esquema `automotive_insurance.silver`. El [setup SQL](notebooks/03_silver_setup.sql) versiona ese paso de forma idempotente. La primera pasada posterior creó las diez tablas. La segunda omitió las diez con cero cambios de versión. El historial conservó la versión 0 y la operación `CREATE TABLE AS SELECT` en cada tabla. La validación independiente confirmó `SILVER_VALIDATION_OK 10 VALIDATED`. Cada huella, Bronze y Silver, fue estable en las tres ejecuciones.

El [informe de cierre](docs/silver_review_03.md) registra las huellas y la procedencia de la evidencia. Las 16 pruebas locales cubren el contrato y las decisiones con la biblioteca estándar. Los controles de calidad sobre tablas reales se ejecutaron en Databricks.

Al cierre de E03 quedaron documentadas 863 pólizas sin vehículo, 825 con varios y 155 siniestros aprobados sin pago. E04 resolvió la interpretación porcentual de `commissions.rate` dentro de la base sintética y mantiene abierta la moneda. La referencia anterior de Bronze es `c9b133f`.

# Memoria del proyecto · Entregable 02 · PASS

## Cierre en Databricks Free Edition

El usuario confirmó la ejecución real de Bronze y la evaluación favorable de ChatGPT Web. Unity Catalog gestiona el volumen `automotive_insurance.landing.insurance_source` y las diez tablas Delta de `automotive_insurance.bronze`. Se verificaron los diez SHA-256 de origen y 55 columnas. La validación independiente devolvió `SNAPSHOT_OK` sobre 73.434 filas, con cero diferencias de contenido y cero PK duplicadas.

El primer intento falló en Spark Connect por `errorifexists`. El control posterior encontró Bronze vacío. La corrección en la celda 3 de 01 registra una vista temporal y usa CTAS exclusivo. El historial confirmó `CREATE TABLE AS SELECT` como última operación de cada tabla y versión 0 en las diez.

La segunda pasada registró `CREATED 0 SKIPPED 10` e `IDEMPOTENCY_OK` con cero cambios de versión. Su `E02_FINGERPRINT` coincide con la de la validación independiente. Falta el registro completo de la primera pasada exitosa, incluidos su resumen y su huella. La [bitácora del Entregable 02](reports/bronze_validation_02.md) conserva la huella comunicada y diferencia la ejecución real de las cuatro pruebas locales simuladas.

## Preparación local previa al cierre

Se verificaron localmente las 73.434 filas preparadas y el manifiesto de aprobación. Se contrastaron `id`, cabeceras, tamaños y huellas en los diez CSV, junto con las diez referencias del informe. Se conservaron las fuentes y evidencias previas. Durante esa revisión inicial, la raíz carecía de metadatos Git y se trabajó localmente.

Se incorporaron cuatro notebooks fuente en `notebooks/`. El contrato común evita divergencias entre ingesta y validación. La lectura usa esquemas STRING explícitos y compara el CSV leído por PySpark con una lectura estricta de los bytes verificados. El preflight global revisa también las tablas existentes antes de cualquier creación. Cada ejecución termina con una huella de identidad y versión de las tablas. El segundo recorrido exige diez omisiones.

Se conservaron los hallazgos de cardinalidad, pagos y franquicia del Entregable 01. En el cierre se inicializó Git en la raíz del proyecto y se preparó una selección explícita de código, pruebas, documentación y reglas de exclusión. Los datasets y los perfiles JSON permanecen locales.

# Memoria del proyecto · Entregable 01

## Adquisición y preservación

25 de diciembre de 2026 según el equipo. Se leyeron README.md, PROJECT_MEMORY.md y CHATGPT_PROJECT_CONTEXT.md antes de iniciar la descarga. Se aprobó [Insurance Sample Database](https://databasesample.com/datasets/insurance-sample-database), v2, 100K, CC0 1.0. Los [términos de Database Sample](https://databasesample.com/terms-of-service) declaran el origen sintético. El proveedor publica 31 tablas y 255.185 filas para esa edición. El total 100K identifica el número de facturas.

Se creó `data/raw/insurance_v2_100k/` para conservar el ZIP original de 4.926.651 bytes. Comandos desde la raíz del proyecto:

```powershell
New-Item -ItemType Directory data/raw/insurance_v2_100k
Invoke-WebRequest 'https://database-sample-website.s3.eu-north-1.amazonaws.com/datasets/insurance-sample-database/v2/flagship/100k/csv.zip' -OutFile data/raw/insurance_v2_100k/csv.zip
Get-FileHash data/raw/insurance_v2_100k/csv.zip -Algorithm SHA256
python -m zipfile -l data/raw/insurance_v2_100k/csv.zip
python prepare_auto.py
Get-FileHash data/prepared/insurance_v2_100k_auto.zip -Algorithm SHA256
```

| Archivo | SHA-256 local |
|---|---|
| Original v2 100K | `04171781e76a61ab68f82bd4867cf27c1fa59e8587cd577b6f14478431b18dc5` |
| Paquete Auto | `f8061571cff1b8a3073554b0275f56dc1c7de4d4adc8f56c6ec305760943c3d8` |

Las huellas fijan la descarga y el paquete locales. Se verificaron los CRC del origen y del paquete. El informe local `reports/insurance_v2_100k.json` incluye los nombres, cabeceras, conteos y SHA-256 de cada tabla de origen, además del esquema y las huellas de salida. El ZIP se leyó directamente para evitar copias descomprimidas de los campos excluidos.

## Pruebas y resultados locales

1. Se contaron 255.185 filas mediante un lector CSV estricto en 31 archivos, incluidas 100.000 facturas. Cada tabla tiene cabecera sin repeticiones, ancho uniforme y claves `id` presentes y únicas. Se revisaron las diez relaciones necesarias en el origen y en los CSV resultantes.
2. Desde la categoría Auto, los planes 1 a 5 aportan respectivamente 475, 1.079, 696, 246 y 171 pólizas. La selección por categoría incluye motocicletas. Para identificar las pólizas se usaron las relaciones del catálogo, independientemente de la presencia de vehículo.
3. Se usó una lista explícita de columnas. Se releyeron los 10 CSV preparados, con 73.434 filas y 55 columnas distribuidas entre tablas. Cero campos vacíos, PK duplicadas, FK huérfanas o errores de tipo. Se validaron los vocabularios cerrados de todas las cadenas. Los esquemas lógicos del informe corresponden a la proyección y su futura lectura.
4. Se cotejaron por separado las filas y columnas de cada CSV empaquetado contra la selección directa del ZIP original. Coincidieron orden, valores y conteos. Los archivos del paquete también coinciden byte por byte con la carpeta preparada.
5. Las 2.667 comisiones enlazan con pagos cuya factura pertenece a la misma póliza. Los 30.408 cobros igualan el importe de su factura. Quedan 2.670 facturas sin pago asociado. El estado de origen `issued` se conserva incluso cuando existe cobro.
6. Los 650 siniestros caen dentro de la vigencia y sus denuncias ocurren desde la fecha del incidente en adelante. Cada siniestro tiene una evaluación. Hay 463 aprobados, 113 denegados y 74 en revisión. Los 308 pagos corresponden a siniestros aprobados. Hay 155 aprobados sin pago asociado en la instantánea. Esa ausencia por sí sola resulta insuficiente para calcular reservas pendientes.
7. La primera prueba restó la franquicia al importe aprobado y produjo 308 diferencias. La [regla detallada del proveedor](https://databasesample.com/datasets/insurance-sample-database) y los 1.000 pagos de la fuente confirman que el pago coincide con `claim_assessments.approved`. Se corrigió la comparación con Decimal y se verificaron 308 coincidencias en Auto. Se conservaron los importes originales y `deductible` por separado.
8. Se compararon las ocho huellas del informe anterior contra los archivos originales del Entregable 00 y el SHA-256 del propio informe contra el registrado al inicio. Todas coinciden. Se mantuvieron los antecedentes de los tres Markdown en sus apartados históricos.

Se realizó la preparación en Windows con Python 3.13.4, biblioteca estándar y PowerShell. El script funciona sin conexión después de la adquisición. La etapa concluye con el paquete local listo para una futura carga.

## Memoria del proyecto · Entregable 00

## Entorno y alcance

25 de diciembre de 2026 según el equipo. Se verificó que el directorio del proyecto estuviera separado del repositorio de la sesión.

`python --version` y `git --version` devolvieron Python 3.13.4 y Git 2.53.0.windows.1. `Get-PSDrive C` registró 47.427.141.632 bytes libres. CIM rechazó la consulta de memoria. GlobalMemoryStatusEx vía ctypes registró 8.269.570.048 bytes físicos visibles y 907.689.984 disponibles en esa medición.

El alcance termina con la validación local. Solo se usaron PowerShell, Git en lectura y la biblioteca estándar de Python. La experiencia previa en otro workspace queda fuera de la evidencia de este proyecto.

## Descarga y trazabilidad

La API pública de Kaggle informó versión 1, CC BY 4.0 y 29.533.062 bytes descomprimidos. Se contrastaron los seis nombres y tamaños con el listado de la API. GenerateRealData declara procedencia totalmente sintética. Esta afirmación se basa en la documentación del autor. La inspección local comprueba estructura y consistencia.

Comandos de obtención ejecutados desde la carpeta del proyecto, con acceso público anónimo:

```powershell
Invoke-RestMethod 'https://www.kaggle.com/api/v1/datasets/view/generaterealdata/synthetic-auto-insurance-claims'
Invoke-RestMethod 'https://www.kaggle.com/api/v1/datasets/list/generaterealdata/synthetic-auto-insurance-claims'
Invoke-WebRequest 'https://www.kaggle.com/api/v1/datasets/download/generaterealdata/synthetic-auto-insurance-claims?datasetVersionNumber=1' -OutFile data/raw/synthetic-auto-insurance-claims.zip
Invoke-WebRequest 'https://raw.githubusercontent.com/generaterealdata/synthetic-datasets/67f648cd463541f24914ef8a02857741cae10c37/auto-insurance-claims/checks.sql' -OutFile data/raw/checks.sql
Get-FileHash data/raw/*.zip
python -m zipfile -l data/raw/synthetic-auto-insurance-claims.zip
python -m zipfile -e data/raw/synthetic-auto-insurance-claims.zip data/raw
python profile_source.py
Get-FileHash reports/source_profile.json
```

El ZIP mide 10.442.081 bytes. SHA-256 local `85ba80a7025a530013cfa0f5ebeac4b8d9beabfb2692c1db92aa2ac5da17b910`. Se contrastaron los seis archivos extraídos con sus miembros del ZIP por SHA-256. El informe detalla las ocho huellas, incluido el SQL de GitHub. Los hashes constituyen una referencia local para detectar cambios posteriores. La comparación externa disponible fue de nombres y tamaños.

## Resultados

- CRC del ZIP correcto, `PRAGMA integrity_check` devolvió `ok` y `PRAGMA foreign_key_check` devolvió cero filas. Se validaron cuatro FK.
- Coincidieron las 192.843 filas por PK y posición en los CSV, después de interpretar fechas, enteros, texto y decimales. Se evaluaron 42 columnas. Cero nulos en SQLite, campos vacíos o de solo espacios en CSV, PK repetidas y filas completas duplicadas.
- El proveedor publica 35 controles satisfactorios. Se revisaron y ejecutaron las 35 consultas SELECT de [checks.sql](https://github.com/generaterealdata/synthetic-datasets/blob/67f648cd463541f24914ef8a02857741cae10c37/auto-insurance-claims/checks.sql) en el orden del archivo. Todas devolvieron 0. Los controles geográficos devuelven un indicador binario. El JSON guarda el escalar de cada consulta.
- Dos ejecuciones completas generaron el mismo SHA-256 del perfil, `38b9c14ee7a1d8a7400c915235a79967990821aaabf7dd50837512f91f754820`. En la primera prueba de desarrollo, un punto y coma en un comentario alteró el conteo de sentencias. Se corrigió el lector local para omitir comentarios de línea.

| Consultas | Qué se verificó | Resultado local |
|---|---|---|
| 1–5 | Unicidad de titular, VIN, número de póliza, vehículo por póliza y número de siniestro | 5/5 |
| 6–9 | Referencias de pólizas, siniestros y pagos | 4/4 |
| 10–13 | Estructura del VIN, correspondencias modelo/marca y ciudad/estado, edad al obtener licencia | 4/4 |
| 14–18 | Duración y estado de póliza, vigencia del siniestro, plazo de denuncia y estado geográfico | 5/5 |
| 19–20 | Frecuencias relativas de granizo e inundación frente a otras regiones | 2/2 |
| 21–25 | Reservas y pagos según estado, unicidad del pago y pólizas terminadas | 5/5 |
| 26–31 | Corte de pérdidas, límites, existencia y suma de pagos, fecha posterior a denuncia | 6/6 |
| 32–35 | Estados según antigüedad y fechas límite de pago y denuncia | 4/4 |

## Límites de la evidencia

El corte del proveedor es 2026-09-30. Los controles 15 y 25 descartan estados incompatibles concretos. El control 13 aproxima la edad con 365,25 días y umbral de 15,99 años. Las consultas 21, 27 y 30 admiten diferencias de hasta 0,011 USD. Los controles 19 y 20 miden patrones agregados. Estos resultados caracterizan la versión 1 y sus reglas sintéticas. La comparación CSV/SQLite conserva el orden de entrega y puede rechazar archivos reordenados.

Para comprobar `.gitignore` se usó `git check-ignore -v --no-index` con la carpeta nueva como árbol de trabajo y metadatos Git existentes de la sesión en lectura. Se probaron datos originales, informe, cachés, credenciales ficticias como rutas y archivos del proyecto. El informe se conserva localmente. No se inicializó un repositorio.
