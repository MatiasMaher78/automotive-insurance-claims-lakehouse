# E07 · Testing, integración continua y reproducibilidad

**PASS · E07 aprobado por ChatGPT Web.** El [workflow de CI](../.github/workflows/ci.yml) finalizó correctamente en GitHub Actions para `332b019`. La suite portable aprobó **119 pruebas en 0,92 s** y la auditoría automática revisó **53 archivos con cero alertas**. La aprobación se apoya en la revisión independiente de los logs del runner y en la evidencia local anterior.

[Ejecución remota](#ejecución-real-en-github-actions) · [Resultados](#resultados-observados) · [Cobertura funcional](#cobertura-funcional) · [Reproducción](#reproducción-desde-la-raíz) · [Actualización controlada](#actualización-controlada-de-databricks) · [Criterios de aceptación](#criterios-de-aceptación)

## Ejecución real en GitHub Actions

**PASS · CI hospedada, evento `push` de `main` en `332b019`.** ChatGPT Web verificó los logs de forma independiente y aprobó el cierre. Durante la revisión documental de E08 se contrastaron el run asociado a ese commit, el historial de pasos y el log accesible de `checks` mediante consultas de lectura a GitHub. Se utilizaron solo resultados agregados.

| Evidencia del run | Resultado observado |
|---|---|
| Revisión y workflow | `332b019` · [CI](../.github/workflows/ci.yml) · `checks` |
| Entorno hospedado | Ubuntu 24.04 · Python 3.13.4 |
| Auditoría del árbol de E07 | 53 archivos revisados y 0 alertas |
| Instalación y compatibilidad | Instalación con hashes y `pip check` satisfactorios |
| Suite portable | **119 passed in 0.92s** |
| Cierre | `success` en los diez pasos del historial, incluidos los internos de preparación y limpieza |

Los **0,92 segundos** corresponden al tiempo informado por pytest. Los seis pasos del YAML y los diez estados del historial describen niveles distintos. En un repositorio autorizado se puede localizar la evidencia en **Actions → CI**, filtrando por `main` y el commit indicado. El informe conserva el vínculo entre revisión y resultado, sin copiar logs privados ni identificadores de ejecución.

La suite de CI cubre la validación estática de los notebooks y de los JSON, los componentes simulados y los contratos de negocio. El control que lee los diez CSV permanece separado en la copia local autorizada. El resultado del evento `push` cierra el criterio de ejecución remota de CI. Los eventos `pull_request` y `workflow_dispatch` están definidos y carecen de evidencia propia en este cierre. Las últimas pruebas de Jobs en Databricks corresponden a E06.

## Punto de partida

Rama `main` sobre `9ebe403` con el índice y el directorio de trabajo limpios al inicio. Se revisaron [README](../README.md), [memoria](../PROJECT_MEMORY.md), [contexto](../CHATGPT_PROJECT_CONTEXT.md) y las evidencias de [Bronze](../reports/bronze_validation_02.md), [Silver](silver_review_03.md), [Reconciliation](financial_review_04.md), [Gold](gold_review_05.md) y [orquestación](orchestration_review_06.md).

El inventario anterior contenía cuatro casos Bronze, dieciséis Silver, veinte financieros, veintidós Gold y veintitrés de orquestación. E05 registró 62 y E06 agregó 23. La primera comprobación de E07 ejecutó las cinco familias juntas con el control de Silver sobre los diez CSV locales.

## Resultados observados

| Ejercicio | Resultado real | Qué acredita |
|---|---|---|
| Base original con los archivos E01 disponibles | **85 aprobadas en 4,48 s** | Las 62 y las 23 previas convivieron en la misma ejecución de pytest |
| Suite portable en el entorno virtual de desarrollo | **119 aprobadas en 2,37 s** | Los contratos compartidos funcionan incluso cuando los datos privados existen fuera de la selección de pruebas |
| Control de Silver con el corte local | **1 aprobada en 2,82 s** | El caso trasladado conservó las verificaciones del manifiesto y de los diez CSV |
| Contrastes locales de E04 y E05 | Ambos terminaron con código 0 | Tres conciliaciones en memoria y las siete consultas de Gold con el adaptador SQLite. El detalle se mantuvo local |
| Copia limpia y segundo entorno virtual | **119 aprobadas en 2,07 s** | Cero fallos, omisiones o deselecciones. Instalación offline con hashes, `pip check` correcto y 52 archivos sin alertas |
| Lectura estática del workflow | YAML válido y seis pasos cotejados localmente | Eventos, permiso de lectura, referencias a acciones, versión de Python y comandos de los cuatro pasos ejecutables |
| GitHub Actions | **PASS remoto** | `push` en `332b019`, Ubuntu 24.04 y Python 3.13.4. Los 119 casos portables pasaron en 0,92 s y el control de 53 archivos registró 0 alertas |
| Databricks | Evidencia histórica E02–E06 | Las ejecuciones reales y Repair run pertenecen a los cierres previos. E07 validó la integración continua en GitHub y las pruebas de desarrollo en local |

La cuenta portable se obtiene con **85 − 1 + 35 = 119**. Las 84 pruebas heredadas que usan solo código público continúan en la colección normal. El caso número 85 de la línea base pasó a [check_silver_snapshot.py](../tests/check_silver_snapshot.py), con preparación y validadores comunes en `SilverFixture`. Se conserva el método `test_prepared_contract_integration`. Al solicitarlo se exige el manifiesto. Un archivo ausente o un digest incompatible produce un fallo explícito. Las pruebas preparadas con datos reales se contabilizan aparte.

### Corrección y reproducción del workflow

El primer borrador de YAML interpretaba el último carácter de `--only-binary=:all:` como separador de una clave. Se cambió únicamente el formato del paso de instalación a `run: |`. Una comparación de bytes confirmó que al invertir esa sustitución se reconstruye el borrador íntegro. La validación local con PyYAML `6.0.3`, disponible en el equipo, leyó seis pasos y comparó el comando original con el valor del bloque una vez retirado su salto final. PyYAML se usó para esa inspección puntual. El pipeline de CI y la suite portable usan las dependencias del [archivo de requisitos](../requirements-test.txt).

```yaml
run: |
  python -m pip install --require-hashes --only-binary=:all: -r requirements-test.txt
```

La validación local empleó Windows, CPython `3.13.4` y un entorno virtual nuevo sin paquetes del sistema. Se descargaron y verificaron previamente las siete ruedas universales con sus SHA-256 públicos. En la copia limpia se usaron `--no-index`, `--no-cache-dir` y una carpeta externa de ruedas, conservando la restricción de binarios y la comprobación de hashes. Se filtraron las variables heredadas y se deshabilitaron los plugins externos de pytest. La suite usa la biblioteca estándar, SQLite en memoria, pytest y SQLGlot. El aprovisionamiento habitual del runner requiere acceso a GitHub y PyPI. Los controles posteriores funcionan con los módulos instalados, sin credenciales de nube ni llamadas a servicios externos.

**Aislamiento de la copia.** Se reunieron los 46 archivos versionados con sus cambios de trabajo y seis archivos nuevos permitidos por Git. Se cotejó cada copia por SHA-256. El único informe dentro de `reports/` fue el cierre Markdown de Bronze, versionado y necesario para los contratos. La copia carecía de datos preparados, manifiesto privado, logs de E06, entornos, cachés y credenciales. Se utilizó metadata Git temporal independiente para que el control de archivos pudiera enumerar la copia, sin alterar el índice de origen. Se comprobó el inventario de archivos tanto al inicio como al final. El recuento de 52 corresponde al ensayo previo a la incorporación del presente documento.

## Cobertura funcional

Los conteos expresan casos ejecutados. La cobertura se clasifica según la dependencia que utiliza el control y la garantía que mide.

| Área | Casos portables | Naturaleza y alcance |
|---|---:|---|
| [Bronze](../tests/test_bronze_ingestion.py) | 4 | Dobles de Spark y catálogo para creación exclusiva, conflictos, limpieza de vistas e idempotencia |
| [Silver](../tests/test_silver.py) | 15 | 9 de reglas, contratos, tipos, claves y huellas locales y 6 de publicación simulada |
| [Reconciliation](../tests/test_reconciliation.py) | 20 | 13 casos con datos sintéticos y SQLite para cobros, pagos, tasas y redondeo. 7 de publicación simulada |
| [Gold](../tests/test_gold.py) | 22 | 14 de grano, calendario, roles de fecha, agregación y KPI. 8 con dobles de catálogo y escritura |
| [Orquestación](../tests/test_orchestration.py) | 23 | 11 contratos de DAG, dependencias, política de reintentos, aislamiento del diseño e inventario, 5 de sonda con widgets simulados y 7 con salidas sintéticas |
| [Activos de CI](../tests/test_ci_assets.py) | 35 | 16 notebooks Python, 5 SQL, 3 casos de inventario y celdas inválidas, 5 SQL negativos, 4 de JSON y 2 de privacidad |
| **Total portable** | **119** | Sin insumos E01 ni salidas privadas |
| Integración Silver del corte | **1 adicional** | Lectura local autorizada. SHA-256, esquemas y relaciones del contrato, cabeceras, tipos, conteos y digest de filas |
| Perfiles de [E04](../tests/check_financial_snapshot.py) y [E05](../tests/check_gold_snapshot.py) | Dos programas independientes | Contrastes de solo lectura que requieren los archivos preparados. Se ejecutan individualmente fuera de pytest |

**Pruebas unitarias y de contrato.** Se comprueban, entre otras reglas, los formatos estrictos de fecha y decimal, los grafos lineales y sus ciclos, el cálculo de importes y los denominadores vacíos. Los ejemplos sintéticos incluyen una factura con cobros fraccionados, un plan sin emisiones y una liquidación de importe cero. Los mismos valores producen el mismo resultado en cada ensayo.

**Componentes simulados.** SQLite ejecuta consultas adaptadas con enteros de escala dos y funciones de referencia. Otros casos proporcionan dobles de Spark, catálogo o widgets. Las simulaciones permiten inyectar colisiones, escrituras parciales, cambios de identidad, dependencias incumplidas y salidas duplicadas. Los permisos efectivos, las transacciones Delta, los tiempos y los reintentos reales se comprueban en Databricks.

**Sintaxis de notebooks.** Hay 16 fuentes Python con 66 celdas y cinco fuentes SQL con 16 celdas. Python compila cada celda de código sin ejecutarla. Los bloques de documentación se reconocen por su marcado. Se resuelven los destinos `%run ./…` y se comprueba la ausencia de ciclos. SQLGlot analiza las celdas SQL en dialecto Databricks. Para `CREATE CATALOG` y `CREATE VOLUME` se valida de forma explícita el patrón idempotente de Unity Catalog, con uno y tres componentes de nombre respectivamente. El notebook 12 debe conservar sus siete SELECT. El análisis estático deja para el runtime de Databricks la resolución de columnas, las expresiones dinámicas de Spark y la ejecución de magias.

**Configuración de Jobs.** Se validan los dos JSON de E06, su lectura estricta, la ausencia de claves duplicadas y constantes numéricas inválidas, los notebooks de destino y los tipos de los campos numéricos. Los controles anteriores exigen las cadenas de cinco y tres tareas, dependencias existentes sin ciclos, `ALL_SUCCESS`, ejecución manual, concurrencia uno, límites, retries y parámetros de la sonda. Los resultados describen las definiciones versionadas. La discrepancia histórica sobre el retry observado en el laboratorio de E06 continúa abierta.

## Reproducción desde la raíz

Usar Git, Python `3.13.4`, una copia de la revisión y un entorno virtual sin paquetes globales. Al revisar el ZIP, extraerlo completo en un directorio nuevo. En esa copia descomprimida, `git init -q` crea los metadatos locales necesarios para listar archivos si el directorio aún carece de Git. En un checkout de Git se usa directamente el repositorio existente.

### PowerShell

```powershell
python -m venv .venv-e07
$py = ".\.venv-e07\Scripts\python.exe"
& $py -I -B -X utf8 tools/check_repository.py
& $py -m pip install --require-hashes --only-binary=:all: -r requirements-test.txt
& $py -m pip check
& $py -B -X utf8 -m pytest -q -ra
```

### Linux y macOS

```bash
python3.13 -m venv .venv-e07
.venv-e07/bin/python -I -B -X utf8 tools/check_repository.py
.venv-e07/bin/python -m pip install --require-hashes --only-binary=:all: -r requirements-test.txt
.venv-e07/bin/python -m pip check
.venv-e07/bin/python -B -X utf8 -m pytest -q -ra
```

`pytest.ini` acota el descubrimiento a `tests/test_*.py`, deshabilita el autodescubrimiento de plugins y la caché de pytest, y aplica configuración estricta. Cada paso debe devolver código 0. En una revisión limpia se esperan 119 pruebas. Para repetir la preparación sin índice de paquetes, reunir primero las ruedas en un directorio privado externo. En la máquina de destino sustituir solo la orden de instalación local por `python -m pip install --no-index --no-cache-dir --find-links RUTA_A_RUEDAS --require-hashes --only-binary=:all: -r requirements-test.txt` con el intérprete del entorno virtual. [Instalaciones seguras con pip](https://pip.pypa.io/en/stable/topics/secure-installs/)

### Controles optativos con el corte local

La verificación exige `reports/insurance_v2_100k.json` y los diez CSV de `data/prepared/insurance_v2_100k_auto/`. Ejecutar con el intérprete del entorno virtual desde una copia autorizada que tenga esos insumos. Estos comandos leen los archivos preparados y generan únicamente resultados locales. Mantener los detalles en privado.

```powershell
& $py -B -X utf8 -m pytest -q -ra tests/check_silver_snapshot.py
& $py -B -X utf8 tests/check_financial_snapshot.py
& $py -B -X utf8 tests/check_gold_snapshot.py
```

El primer comando ejecuta el caso real de Silver que se encontraba en `test_silver.py`. Para auditar todos los casos juntos en el entorno con los insumos, usar `python -B -X utf8 -m pytest -q -ra tests tests/check_silver_snapshot.py`. El caso local exige la existencia del manifiesto. Si falta un CSV o una huella cambia, la comprobación falla.

## Dependencias y entorno

Se eligió la misma versión de Python empleada en el proyecto y verificada localmente. `pytest` ejecuta los casos `unittest` existentes y las pruebas parametrizadas nuevas. SQLGlot aporta el parser de SQL. Las cinco dependencias transitivas de pytest, incluida la dependencia exclusiva de Windows, también tienen versión y hash. Python aporta `ast`, `sqlite3`, `unittest.mock`, `graphlib` y `hashlib`. El archivo de requisitos conserva los hashes de los binarios fijados. Revisar licencias, compatibilidad, hashes y resultados offline al actualizar las versiones. [Configuración de pytest](../pytest.ini) · [Versiones y hashes](../requirements-test.txt) · [SQLGlot](https://sqlglot.com/) · [Plugins de pytest](https://docs.pytest.org/en/stable/how-to/plugins.html)

## Integración continua y privacidad

El [workflow](../.github/workflows/ci.yml) escucha `push`, `pull_request` y `workflow_dispatch` con `contents: read`. El Job `checks` usa `ubuntu-24.04` y un timeout de diez minutos. Checkout descarta la persistencia de credenciales. Las dos acciones se fijan a commits completos de sus repositorios oficiales. La ejecución manual requiere que el workflow esté presente en la rama predeterminada. [Eventos de GitHub Actions](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) · [Seguridad en Actions](https://docs.github.com/en/actions/reference/security/secure-use)

Después del checkout y la preparación de Python, el runner ejecutó la inspección del repositorio, instaló wheels con versiones y SHA-256 fijados, comprobó las dependencias y ejecutó pytest. La salida de la suite y las marcas de los pasos aprobaron el flujo completo. El control con Silver y los perfiles SQLite del corte usan material local excluido. La instalación de paquetes en CI requiere acceso al índice de paquetes. Los tests se ejecutan con los paquetes instalados y los archivos portables.

[check_repository.py](../tools/check_repository.py) revisa archivos rastreados y candidatos nuevos admitidos por Git. Restringe tipos y carpetas, limita tamaño a 512 KiB y rechaza enlaces simbólicos, texto inválido, binarios, rutas de evidencia, tokens conocidos, credenciales, correos, directorios personales y patrones de salida cruda. Las excepciones se limitan a los dos JSON públicos de Jobs, el Markdown de Bronze y las configuraciones del proyecto, entre ellas el workflow. El programa informa regla, índice y línea sin imprimir valores. Se calibró la detección de dominios públicos para admitir los enlaces de documentación de Databricks. Las pruebas negativas usan valores sintéticos.

Antes de incluir archivos en Git, ejecutar el control y revisar `git status --short --untracked-files=all`, `git diff --check` y la selección explícita de rutas. Una vez preparado un índice autorizado, contrastar `git diff --cached --name-only` y `git diff --cached --check`. Los archivos ignorados siguen excluidos, mientras que una ruta privada ya incorporada por la fuerza se inspecciona como archivo rastreado. Este control heurístico revisa el árbol visible en el checkout. La revisión humana previa conserva su importancia para datos incrustados, formatos inéditos e historial de cambios. CI puede bloquear una revisión que ya llegó a GitHub. La prevención previa al envío empieza localmente con `.gitignore` y el cotejo del árbol.

## Integridad de E02 a E06

`9ebe403` es la revisión base. Se compararon contra HEAD los 33 archivos previos dentro de `notebooks/`, `jobs/`, `docs/` y `reports/`. Coincidieron sus contenidos. Siguen idénticos los 21 notebooks, ambas definiciones y el cotejador de E06. Las siguientes referencias provienen de los cierres existentes, contrastados con `jobs.check_evidence.baseline()` y los contratos ya aprobados.

```text
E02_FINGERPRINT = 0585838822ce5f8237aa742cfc725db895b02dc5f338636bcb84fb3b84174b22
E03_FINGERPRINT = 091a01771d3820116a31b75086b0535b173aa88cdeac75a6a5a53f695f1b7bf1
E04_FINGERPRINT = f5ef8ab8020b7971dc7fcb567b11bdee2ff1d4b2208ae926a06302809c80d442
E05_FINGERPRINT = 31a7b0adc8cd8e432a32c6cd87461f8c8ae584985618ebf2bb850f49a69d5395
```

Este control comprueba que el proyecto conserva las referencias locales. Las últimas evidencias reales del corte son las de [E06](orchestration_review_06.md), con 31 tablas y 254.323 filas. Las huellas vivas y los permisos de ejecución solo se observan en el workspace. Durante E07 no se ejecutaron Jobs, consultas remotas ni escrituras Delta.

## Actualización controlada de Databricks

**Procedimiento manual para una futura revisión autorizada.** El alcance de E07 llega hasta CI. La actualización de notebooks y Lakeflow Jobs requiere una aprobación específica.

1. **Delimitar el cambio.** Identificar revisión candidata, notebooks afectados, referencias `%run`, tareas y contratos. Designar responsable, revisor, ventana de operación y criterio de reversión. Comparar las definiciones de [principal](../jobs/automotive_insurance_lakehouse.json) y [laboratorio](../jobs/automotive_insurance_recovery_lab.json) con su configuración efectiva en la interfaz. Registrar diferencias, especialmente retries, Run as, permisos, rutas y cómputo.
2. **Probar y preparar el regreso.** Exigir CI satisfactoria de la revisión propuesta y las pruebas locales aplicables. Guardar en privado una copia del código y configuración anteriores. Confirmar el corte aprobado y el inventario en lectura. Ante cambios de identidad, filas o historial, detenerse y escalar la divergencia.
3. **Publicar en una ruta de revisión.** Tras la autorización, importar como notebooks fuente las entradas y sus módulos vecinos en una carpeta aislada. Mantener los nombres y revisar cabeceras, celdas, parámetros y resolución de `%run`. Verificar mínimos de Unity Catalog para la identidad efectiva. Conservar las fuentes y tablas existentes.
4. **Comparar y activar manualmente.** Con los Jobs inactivos y el workspace sin escritores concurrentes, revisar campo por campo y aplicar solo las rutas o campos aprobados. Confirmar Serverless, `ALL_SUCCESS`, límite de una ejecución, política de cola, timeouts, autooptimización, parámetros y ejecución bajo demanda. Mantener el ensayo aislado del principal. Registrar la revisión efectiva.
5. **Aceptar o revertir.** Ejecutar únicamente una prueba remota autorizada, cotejar huellas, historial, filas, acciones, importes y calidad según la [guía E06](orchestration_runbook_06.md). Ante fallo, detener la publicación, conservar la evidencia y restaurar manualmente las referencias y configuración anteriores tras revisión. La reversión de código y cualquier intervención sobre datos son decisiones independientes. Examinar las tareas afectadas antes de una reparación selectiva y conservar el historial del intento inicial. [Configuración de Jobs](https://docs.databricks.com/aws/en/jobs/configure-job) · [Repair run](https://docs.databricks.com/aws/en/jobs/repair-job-failures)

## Criterios de aceptación

| Criterio | Estado de la evidencia |
|---|---|
| Ejecutar la línea base completa y retener cada control | 85 aprobadas inicialmente, 84 heredadas portables y un control de Silver conservado por separado |
| Comprobar los activos y fallos sintéticos | 35 casos nuevos aprobados, dentro de las 119 pruebas portables |
| Aislar datos, paquetes y autenticación | Entorno limpio y copia portable verificados. Dependencias bloqueadas con hashes y `pip check` correcto |
| Preservar las capas aprobadas | Comparación estática de los 33 archivos y las cuatro referencias del proyecto |
| Revisar y mantener | Guía local, actualización manual y documentos de continuidad preparados para evaluación |
| Ejecutar el workflow en GitHub | **PASS** · `checks` terminó en `success` para `332b019`. Las cifras verificadas constan en la sección de ejecución real |

## Competencias profesionales

- Definir qué evidencia respalda cada afirmación de calidad y qué verificaciones requieren acceso al workspace.
- Diseñar una revisión reproducible con datos sintéticos y conservar la verificación más exigente del corte local.
- Acordar criterios de autorización, diagnóstico y reversión para actualizaciones con impacto sobre varias capas.

## Skills técnicas

- Pytest y unittest, SQLite en memoria, dobles de componentes, compilación estática por celda, grafos y validación estricta de JSON.
- SQLGlot con dialecto Databricks, reglas acotadas para Unity Catalog y controles de privacidad con casos negativos.
- Entornos virtuales, instalación reproducible por SHA-256, GitHub Actions con permisos de lectura y comprobación offline en una copia limpia.

## Seguimiento de E08

El cierre E08 añade `LICENSE` en la raíz y amplía [la prueba existente de rutas](../tests/test_ci_assets.py). El control local conserva el análisis del contenido de cada archivo. El inventario candidato pasa a 57 archivos y la suite portable mantiene 119 casos. La ejecución hospedada de E07 auditó los 53 archivos de su propia revisión. [Resultados locales del cierre de E08](portfolio_review_08.md#cierre-local)
