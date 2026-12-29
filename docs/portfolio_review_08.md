# E08 · Revisión de portfolio

**E07 y E08 PASS · Revisión técnica y documental aprobada por ChatGPT Web · Repositorio privado**

Esta entrega reúne la documentación, la licencia y el ajuste del control de privacidad posteriores a `332b019`. El punto de entrada es el [README](../README.md). El conjunto de revisión conserva las rutas del proyecto para contrastar cada afirmación con su contrato, consulta o prueba.

## Recorrido de evaluación

| Público | Pregunta para evaluar | Dónde verificarla |
|---|---|---|
| Selección y responsables de negocio | ¿Qué decisión permite tomar el modelo y qué condiciones exige? | [Caso de pagos](../README.md) y [consulta de segmentación](architecture_08.md) |
| Ingeniería de datos | ¿Se conserva el grano al cruzar documentos y movimientos? | [Contrato de conciliación](financial_contract_04.md), [modelo dimensional](architecture_08.md#modelo-dimensional) e [implementación](../notebooks/09_gold_model.py) |
| Analítica | ¿Se pueden recalcular las métricas usando las fechas y denominadores correctos? | [15 KPI](gold_contract_05.md), [siete consultas](../notebooks/12_gold_analytics.sql) y [resultados E05](gold_review_05.md) |
| Operaciones | ¿Se distinguen idempotencia, reintentos y reparación selectiva? | [Job principal](../jobs/automotive_insurance_lakehouse.json), [sonda](../jobs/automotive_insurance_recovery_lab.json) y [cierre E06](orchestration_review_06.md) |
| Revisión de código | ¿Se puede probar en local y distinguir una simulación de la evidencia remota? | [Pruebas y CI](testing_review_07.md), [suite portable](../tests/) y [workflow](../.github/workflows/ci.yml) |
| Titular del proyecto | ¿Qué se expondría con un cambio de visibilidad? | [Licencias, privacidad e historia alcanzable](publication_review_08.md) |

## Qué se puede comprobar

- **Databricks E02–E06.** El inventario independiente coincidió en 31 tablas administradas y 254.323 filas físicas. El Job principal completó cinco tareas. El ensayo de fallo y reparación transcurrió en un Job aislado. Las evidencias proceden de los cierres anteriores.
- **GitHub Actions E07.** ChatGPT Web aprobó el log real de `332b019` en Ubuntu 24.04 con Python 3.13.4. Hubo 119 pruebas aprobadas en 0,92 s, 53 archivos auditados y cero alertas. Todos los pasos finalizaron con éxito. El tiempo de pytest mide únicamente la suite.
- **Revisión documental E08.** El nuevo texto vincula la evidencia de las capas con el grano, la procedencia y los roles de fecha. Los dos diagramas Mermaid se renderizaron localmente y se inspeccionaron en imagen. El primero muestra la entrada doble de Gold y el segundo distingue las dos cadenas de tareas. Las representaciones del ZIP permiten revisarlos sin un visor Mermaid.
- **Cálculo derivado.** Las 463 aprobaciones incluyen 308 con movimiento y 155 sin él. Al restar 47 aprobaciones por cero quedan 108 con importe positivo. El saldo de control se obtiene por diferencia entre aprobado y liquidado, con la condición de coincidencia registrada en E04. La consulta ilustrativa documenta una forma de reproducir el desglose. Los importes se expresan en la unidad original.
- **Límites.** Se desconoce la moneda y la identidad del agente queda fuera del corte. El vínculo póliza–vehículo admite varios vehículos. El estado actual y los periodos observados limitan la interpretación histórica y actuarial. La automatización validada incluye CI y Jobs bajo demanda. El despliegue continúa siendo manual.

## Competencias profesionales

| Competencia | Evidencia concreta |
|---|---|
| Análisis de negocio | Separar expedientes sin movimiento de pagos registrados en cero antes de proponer una revisión operativa. |
| Comunicación técnica | Ofrecer una lectura breve y una segunda ruta con claves, hechos, diccionario, reglas y excepciones verificables. |
| Gestión del cambio | Registrar la evidencia que respalda cada cierre y mantener permisos de ejecución y publicación explícitos. |

## Habilidades técnicas

| Área | Evidencia concreta |
|---|---|
| Ingeniería y calidad | Comparación de esquemas y contenido, control de cardinalidad y conciliación decimal en PySpark y Delta. |
| Analítica dimensional | Calendario con roles, hechos por evento y agregación previa al cruce de movimientos en Spark SQL. |
| Operación y reproducibilidad | Lakeflow Jobs, reparación selectiva, fixtures deterministas, CI con hashes fijados e inventario de objetos Git. |

## Paquete revisado por ChatGPT Web

La copia contiene los 53 archivos de la base con las actualizaciones del README, los dos documentos de continuidad y el informe E07, más las tres guías de E08. Las imágenes `medallion.png` y `orchestration.png` en `review/` son vistas auxiliares exclusivas del ZIP. La carpeta `review/` queda fuera del inventario de Git. Para recrear el control de CI, usar solo los 56 archivos del proyecto en una copia de trabajo con Git. Las instrucciones de [E07](testing_review_07.md) requieren una raíz Git.

**Criterios de la revisión independiente**

1. Confirmar que la portada se comprende sin conocer los entregables anteriores. Contrastar el caso de siniestros con las clasificaciones y sumas de E04 y E05.
2. Seguir las flechas desde Silver hasta Gold y comparar cada tarea de orquestación con sus dependencias JSON. Comprobar la independencia del ensayo de reparación.
3. Distinguir la CI sobre la base de E07 de los controles ejecutados en Databricks. Verificar la procedencia de las fuentes externas y la información visible.
4. Registrar el dictamen técnico y las decisiones editoriales del titular. ChatGPT Web aprobó E08 y el titular eligió MIT para el trabajo propio.

## Cierre local

- **Derechos.** [MIT](../LICENSE) para el código, la documentación y los diagramas propios. Copyright © 2026 Matías Maher. Se conservan las [atribuciones y licencias de terceros](publication_review_08.md).
- **Integridad.** El ZIP revisado de 56 archivos sirve de referencia previa a la licencia. El índice incorpora `LICENSE` como archivo 57. Se cotejaron los notebooks, los Jobs y las huellas aprobadas con la base Git y el paquete.
- **Pruebas locales.** La suite portable aprobó los 119 casos, incluido el control de rutas ampliado en la misma prueba. El control de Silver con el manifiesto y los perfiles de conciliación y Gold se ejecutaron por separado con los archivos locales de solo lectura.
- **Privacidad.** Se inspeccionaron los seis commits de `main`, las 71 versiones únicas de archivos y el árbol preparado de 57 archivos. El control local registró cero alertas y la revisión complementaria cerró los candidatos de pruebas numéricas y estados agregados de E06.
- **Estado de entrega.** La selección local consta de diez archivos. El mensaje propuesto es `docs: finalize lakehouse portfolio and add MIT license`. La creación del commit, la subida y el cambio de visibilidad quedan pendientes de autorización. La última CI remota acreditada corresponde al cierre E07.

[Continuidad](../CHATGPT_PROJECT_CONTEXT.md) · [Memoria técnica](../PROJECT_MEMORY.md)
