# De la fuente a la decisión de pago

[Inicio](../README.md) · [Arquitectura Medallion](../README.md#arquitectura-medallion) · [Orquestación](../README.md#orquestación-y-recuperación) · [Modelo Gold](gold_contract_05.md) · [SQL de los KPI](../notebooks/12_gold_analytics.sql)

Una fila puede representar una póliza, una factura, un siniestro o un movimiento. Elegir esa unidad de análisis determina qué se puede sumar, qué fecha usar y qué pregunta responde el indicador. Este documento sigue dos importes en el Lakehouse, la prima cobrada y la indemnización registrada.

## Siniestros para revisar

**Pregunta operativa.** Si el equipo tuviera que revisar aprobaciones sin pago, ¿qué casos justificarían mirar el importe aprobado? Primero se cuentan las filas de liquidación para cada siniestro. Luego se incorpora ese conteo a las aprobaciones. Un movimiento por cero es un registro válido.

La siguiente consulta de lectura reproduce el criterio a partir de los hechos publicados. Es un ejemplo de análisis para una futura sesión autorizada. Los totales de referencia proceden de los [controles E04](financial_review_04.md) y los [KPI E05](gold_review_05.md).

```sql
WITH movimientos AS (
    SELECT claim_id, count(*) AS cantidad
    FROM automotive_insurance.gold.fact_claim_payments
    GROUP BY claim_id
)
SELECT
    CASE
        WHEN m.cantidad > 0 THEN 'con movimiento'
        WHEN c.approved_amount = 0 THEN 'sin movimiento, aprobado cero'
        WHEN c.approved_amount > 0 THEN 'sin movimiento, aprobado positivo'
        ELSE 'revisar aprobación'
    END AS grupo,
    count(*) AS siniestros,
    sum(c.approved_amount) AS importe_aprobado
FROM automotive_insurance.gold.fact_claims AS c
LEFT JOIN movimientos AS m ON c.claim_id = m.claim_id
WHERE c.claim_status = 'approved'
GROUP BY 1
ORDER BY 1;
```

| Siniestros aprobados | Casos | Importe aprobado |
|---|---:|---:|
| Con movimiento coincidente | 308 | 339.127,98 |
| Sin movimiento, con aprobación cero | 47 | 0,00 |
| Sin movimiento, con aprobación positiva | **108** | **209.900,88** |
| **Total** | **463** | **549.028,86** |

Los 121 movimientos por importe cero se encuentran en el primer grupo. Si se filtrara solo por importe pagado igual a cero tras rellenar los ausentes, estos casos quedarían mezclados con los 155 sin movimiento. La selección de 108 expedientes indica una prioridad de revisión. Evaluar una deuda exige fechas y condiciones de exigibilidad.

## Flujo de datos y decisiones

**Corte de origen.** [Fuente vigente](https://databasesample.com/datasets/insurance-sample-database) sintética, v2, 100K. El ZIP completo contiene 31 tablas y 255.185 filas. El nombre 100K alude a 100.000 facturas de todas las categorías. La preparación sigue `policy_categories.name = 'Auto'`, plan y póliza. Se conservan los cinco planes del proveedor, incluido Motorcycle. El volumen de 31 destinos que muestra el inventario final deriva de la reorganización de diez entradas a lo largo de cuatro capas.

| CSV de Bronze y tabla tipada en Silver | Filas en cada capa | Una fila por |
|---|---:|---|
| `policy_categories` | 1 | Categoría |
| `policy_plans` | 5 | Plan |
| `policies` | 2.667 | Póliza |
| `vehicles` | 3.000 | Vehículo |
| `invoices` | 33.078 | Factura |
| `payments` | 30.408 | Cobro de prima |
| `commissions` | 2.667 | Comisión |
| `claims` | 650 | Siniestro |
| `claim_assessments` | 650 | Evaluación |
| `claim_payments` | 308 | Indemnización |
| **Total por capa** | **73.434** | Diez relaciones de origen |

**Validación antes de publicar.** Bronze compara el contenido de cada archivo con su tabla Delta y conserva procedencia. Silver controla la representación antes de convertir a `DECIMAL(18,2)`, preserva metadatos y evalúa relaciones. La conciliación comienza con la capa tipada. Gold también consulta Silver para conservar los eventos detallados.

**Conciliación de tres documentos.** [Consultas E04](../notebooks/06_reconciliation_queries.py) · [Controles E04](../notebooks/06_reconciliation_controls.py) · [Contrato financiero](financial_contract_04.md)

| Salida | Grano | Regla de decisión |
|---|---|---|
| `invoice_reconciliation` | Una factura | Agregar cobros por factura y comparar el total con el emitido. Conservar los documentos sin movimiento |
| `claim_reconciliation` | Un siniestro | Contrastar el aprobado con el total de liquidaciones. El aprobado incorpora la franquicia. Se conserva el conteo de pagos y la diferencia queda en `NULL` si falta el movimiento |
| `commission_reconciliation` | Una comisión | Comprobar el vínculo con pago, factura y póliza. Contrastar importe registrado con la base cobrada por la tasa porcentual y redondear a dos decimales por comisión |

En el corte hay 2.667 comisiones correctamente vinculadas. En 1.694 el redondeo del producto modificó el valor teórico. Los 2.667 importes registrados coinciden con el esperado a dos decimales. La identidad del agente conserva el estado `agent_check = NOT_EVALUABLE`.

[Silver](silver_review_03.md) documenta 863 pólizas sin vehículo y 825 con más de uno. El modelo conserva el siniestro al nivel de póliza y plan. El mismo razonamiento se aplica a la relación entre comisiones y cobros. Una base de pago se debe contar una sola vez.

## Modelo dimensional

[Proyección de tablas](../notebooks/09_gold_model.py) · [Controles por clave](../notebooks/09_gold_controls.py) · [Diagrama relacional](gold_contract_05.md#diagrama-de-relaciones)

La cartera usa las claves técnicas de la fuente en un único corte. Conservar `policy_key` y `plan_key` permite recalcular las proyecciones con la misma identidad. El plan se obtiene de la póliza y se verifica esa pareja en los hechos. Los atributos históricos de tipo SCD2 requerirían eventos o versiones adicionales.

| Dimensión | Filas | Función |
|---|---:|---|
| `dim_date` | 1.277 | Día civil en formato entero YYYYMMDD. Se aplica al calendario de la póliza y a cada evento. |
| `dim_plan` | 5 | Un plan con categoría, límite de cobertura y prima mínima. La categoría es única en el corte. |
| `dim_policy` | 2.667 | Una póliza con plan, estado y fechas de vigencia. Los atributos conservan el estado del corte. |

| Hecho | Una fila por | Clave | Filas | Medida ilustrada | Total |
|---|---|---|---:|---|---:|
| `fact_invoices` | Factura emitida | `invoice_id` | 33.078 | `amount_due` | 4.212.109,90 |
| `fact_payments` | Cobro de prima | `payment_id` | 30.408 | `amount_paid` | 3.871.644,85 |
| `fact_claims` | Siniestro con su evaluación | `claim_id` | 650 | `approved_amount` | 549.028,86 |
| `fact_claim_payments` | Movimiento de liquidación | `claim_payment_id` | 308 | `paid_amount` | 339.127,98 |
| `fact_commissions` | Comisión por cobro vinculado | `commission_id` | 2.667 | `commission_amount` | 33.950,11 |

**Roles temporales.** El calendario cubre los días de 2023-01-01 a 2026-06-30, inclusive. Para analizar diferentes fechas de un mismo documento, usar alias de `dim_date`. Los 1.277 días forman 42 meses. La fecha de evaluación corresponde a la evaluación del siniestro en la fuente.

| Tabla | Evento o vigencia | Claves de calendario |
|---|---|---|
| `dim_policy` | inicio y fin | `start_date_key`, `end_date_key` |
| `fact_invoices` | emisión y vencimiento | `issue_date_key`, `due_date_key` |
| `fact_payments` | cobro | `payment_date_key` |
| `fact_claims` | incidente, denuncia y evaluación | `incident_date_key`, `report_date_key`, `assessment_date_key` |
| `fact_claim_payments` | liquidación | `settlement_date_key` |
| `fact_commissions` | registro de la comisión | `commission_date_key` |

Las cinco tablas de hechos suman 67.111 filas. Se conservaron además los 1.285.688,50 de pérdida estimada y los 325.000,00 de franquicia en `fact_claims`. Se cotejaron por concepto siete importes. Son medidas en unidades de origen y el contrato mantiene `currency_status = UNSPECIFIED`.

## Qué mide cada consulta

| Consulta | Indicadores | Lectura correcta |
|---|---|---|
| 1 | K01 | Contar las 2.667 pólizas de todos los estados |
| 2 | K02–K05 | Medir el cobro completo por número de facturas emitidas. Tasa conjunta de 91,9282 % con denominador protegido |
| 3 | K06–K07 | Comparar series mensuales independientes de emisión y cobro. El efectivo recibido puede incluir facturas de otros meses |
| 4 | K08–K12 | Contar siniestros según mes de reporte y estado observado al corte. Aislados 155 aprobados sin liquidación |
| 5 | K13 | Contar movimientos y sumar importe según la fecha efectiva de liquidación. Incluir los 121 ceros |
| 6 | K14 | Separar comisiones por mes de registro y estado. El instante del pago al agente sigue sin confirmarse |
| 7 | K15 | Agregar cada proceso por separado, enlazar por plan y calcular la tasa con los conteos agregados |

**Ejemplo de interpretación.** En enero de 2023 se emitieron 76 facturas y se recibieron 27 cobros. Comparar esos flujos sirve para analizar actividad. Para medir el porcentaje de las facturas de enero que terminaron completamente cobradas, se elige esa cohorte de emisión y se usa el estado conciliado de cada factura. Dividir los 27 movimientos de enero por las 76 emisiones mezclaría conjuntos de origen.

[Quince definiciones con numerador, denominador y límite](gold_contract_05.md) · [Siete consultas analíticas](../notebooks/12_gold_analytics.sql) · [Resultados comprobados](gold_review_05.md)

## Operación de referencia

El Job `automotive_insurance_lakehouse` tiene una única ejecución concurrente, activación bajo demanda y dependencias `ALL_SUCCESS`. Cada notebook de ingesta verifica el destino antes de escribir. Ante un destino existente acepta únicamente resultados equivalentes. Cada una de sus dos pasadas internas comprueba el mismo corte. El notebook 11 recalcula las ocho proyecciones esperadas en una sesión independiente. Esas pasadas difieren de los intentos automáticos registrados por Jobs.

| Tarea | Notebook | Requisito | Tiempo observado | Retries previstos |
|---|---|---|---:|---:|
| `bronze_ingestion` | [01_bronze_ingestion](../notebooks/01_bronze_ingestion.py) | Inicial | 2 min 22 s | 0 |
| `silver_ingestion` | [04_silver_ingestion](../notebooks/04_silver_ingestion.py) | bronze_ingestion | 4 min 18 s | 0 |
| `financial_reconciliation` | [07_reconciliation_ingestion](../notebooks/07_reconciliation_ingestion.py) | silver_ingestion | 3 min 45 s | 0 |
| `gold_ingestion` | [10_gold_ingestion](../notebooks/10_gold_ingestion.py) | financial_reconciliation | 5 min 37 s | 0 |
| `final_validation` | [11_gold_validation](../notebooks/11_gold_validation.py) | gold_ingestion | 2 min 50 s | 1 |

El tiempo completo fue 18 min 57 s. Las duraciones de las tareas sumaron 18 min 52 s. La diferencia de cinco segundos permanece sin atribución. El principal presentó cinco resultados exitosos. El historial disponible para esta revisión deja sin determinar los intentos efectivos del principal.

El nombre usado en la prueba remota fue `automotive_insurance_recovery_test`. La definición de referencia conserva `automotive_insurance_recovery_lab`. La segunda tarea del ensayo falló intencionalmente en dos intentos, con un reintento automático frente a cero previstos. La reparación manual concluyó en 1 min 42 s acumulados. La sonda no accede al Lakehouse. [Guía de operación](orchestration_runbook_06.md) · [Historial aprobado](orchestration_review_06.md)

## Cómo reproducir el corte en un entorno autorizado

La [suite portable](testing_review_07.md) es el camino más corto para revisar el proyecto. Los pasos siguientes reproducen la preparación y describen la ruta manual de Databricks para una revisión independiente que disponga de autorización. El SHA-256 del origen, los conteos y las huellas de destino pertenecen al corte documentado.

1. Obtener del [proveedor](https://databasesample.com/datasets/insurance-sample-database) la versión 2, edición 100K en formato CSV. Conservar el ZIP en `data/raw/insurance_v2_100k/csv.zip`. El [preparador](../prepare_auto.py) valida la huella fijada, selecciona Auto y comprueba la salida antes de publicarla localmente. Desde la raíz se invoca con `python prepare_auto.py`.
2. Verificar los diez CSV de `data/prepared/insurance_v2_100k_auto/` y el manifiesto `reports/insurance_v2_100k.json`. El [contrato Bronze](../notebooks/00_bronze_contract.py) contiene las referencias aprobadas. Se pueden ejecutar los [controles específicos del corte](testing_review_07.md) en el entorno local autorizado. Los originales y las salidas permanecen fuera de Git.
3. Para una instalación nueva, seguir los setup [00](../notebooks/00_unity_catalog_setup.sql), [03](../notebooks/03_silver_setup.sql), [06](../notebooks/06_reconciliation_setup.sql) y [09](../notebooks/09_gold_setup.sql) en Unity Catalog y las instrucciones del [cierre Bronze](../reports/bronze_validation_02.md). La ruta de lectura esperada es `/Volumes/automotive_insurance/landing/insurance_source/insurance_v2_100k_auto`. El desarrollo usa un volumen administrado con acceso de lectura para la identidad de ejecución.
4. La reproducción completa en otro workspace requiere un corte de validación independiente. Las huellas incorporan identidad e historial Delta. Una creación nueva genera otras identidades. Los controles aprobados detienen la carga cuando cambia una fuente. Conservar esas barreras y obtener una aprobación separada de cualquier nueva línea base.
5. En el workspace ya validado se parte del inventario de 31 objetos. La [guía E06](orchestration_runbook_06.md) detalla el control de versiones, las cuotas y los permisos necesarios antes de iniciar una nueva ejecución autorizada.

[Evidencia de las capas](../README.md) · [Regresar al informe de revisión](portfolio_review_08.md)
