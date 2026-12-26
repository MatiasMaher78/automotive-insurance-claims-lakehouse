# E05 · Contrato dimensional y diccionario de KPI

[Informe de cierre · PASS](gold_review_05.md) · [Proyecciones](../notebooks/09_gold_model.py) · [Consultas K01–K15](../notebooks/12_gold_analytics.sql)

## Decisiones de diseño

El modelo responde tres preguntas independientes. ¿Cuánto se emitió y cuándo se cobró? ¿Qué siniestros se aprobaron y cuáles tuvieron movimientos? ¿Qué comisiones figuran pagadas o pendientes por plan? Cada proceso tiene su propio grano. La póliza, el plan y el calendario permiten comparar agregados compatibles.

Se conserva la clave técnica estable del sistema fuente para póliza y plan. En este snapshot de un solo origen, cada ID identifica una sola entidad y evita reasignar claves por orden de ejecución. Los nombres pueden cambiar o repetirse. Una clave sustituta secuencial requeriría mantener un mapa persistente para conservar esa identidad. Para la fecha se deriva un entero YYYYMMDD del día civil. Los IDs de documentos y movimientos conservan el vínculo con las fuentes. Las asignaciones están en `GRAINS`.

Las dimensiones describen una única instantánea. Se crean una vez y en cada reejecución se verifica la igualdad exacta. Un cambio en las fuentes, el contrato o el destino requiere revisión de una nueva publicación. El modelo conserva únicamente los atributos observados. El inicio y fin de póliza describen el contrato. Los estados carecen de historial de transiciones.

### Diagrama de relaciones

Cada línea va del lado único al lado múltiple. La fecha representa diez relaciones lógicas, cada una con su propio alias en SQL.

```mermaid
erDiagram
    dim_plan ||--o{ dim_policy : plan_key
    dim_date ||--o{ dim_policy : "inicio y fin"
    dim_policy ||--o{ fact_invoices : policy_key
    dim_policy ||--o{ fact_payments : policy_key
    dim_policy ||--o{ fact_claims : policy_key
    dim_policy ||--o{ fact_claim_payments : policy_key
    dim_policy ||--o{ fact_commissions : policy_key
    dim_plan ||--o{ fact_invoices : plan_key
    dim_plan ||--o{ fact_payments : plan_key
    dim_plan ||--o{ fact_claims : plan_key
    dim_plan ||--o{ fact_claim_payments : plan_key
    dim_plan ||--o{ fact_commissions : plan_key
    dim_date ||--o{ fact_invoices : "emisión y vencimiento"
    dim_date ||--o{ fact_payments : "cobro"
    dim_date ||--o{ fact_claims : "incidente, reporte y evaluación"
    dim_date ||--o{ fact_claim_payments : "liquidación"
    dim_date ||--o{ fact_commissions : "registro de comisión"
```

Cada hecho tiene `policy_key` y `plan_key`. La ruta directa al plan evita pasar por la póliza para agregar por producto. Se valida que la pareja pertenezca a una misma póliza. En un modelo semántico futuro conviene elegir una ruta activa por filtro para evitar caminos ambiguos. Los enlaces factura–cobro, siniestro–liquidación y cobro–comisión permiten rastrear documentos. Para combinar importes, agregar primero cada proceso al mismo grano y luego unir por la clave común, como en K15.

### Dimensiones

| Tabla y propósito | Grano y clave | Atributos y fuente | Aplicación |
|---|---|---|---|
| `dim_date` · análisis temporal | Un día natural. Fecha ISO → `date_key` | `calendar_date`, `calendar_year`, `quarter_number`, `month_number`, `year_month`, `day_of_month`, `iso_weekday` de lunes 1 a domingo 7 | Los cinco hechos y la vigencia contractual |
| `dim_plan` · segmentación de producto | Un plan. `policy_plans.id` → `plan_key` | `plan_name`, `max_coverage`, `min_premium` y `category_id`, `category_name` por `policy_categories.id = policy_plans.category_id` | Los cinco hechos y la póliza. La única categoría observada se integra en los cinco planes |
| `dim_policy` · cartera | Una póliza. `policies.id` → `policy_key` | `plan_key`, `policy_status`, `start_date_key`, `end_date_key`, `coverage` y `premium` de Silver | Relaciona los cinco procesos con el contrato. Prima y cobertura son atributos contractuales, ajenos a la suma de movimientos |

El calendario usa el mínimo de todos los mínimos y el máximo de todos los máximos observados en Silver. El rango inclusivo va de 2023-01-01 a 2026-06-30, con 1.277 días continuos y 42 meses. El conteo fijo es una aserción del snapshot. Los extremos se calculan en cada pasada. Un mes dentro de la vigencia contractual puede carecer de movimientos.

### Matriz de grano, procedencia y aditividad

En esta matriz S representa `silver` y R representa `reconciliation` dentro del catálogo aprobado. Las tablas de hechos cuentan una fila por PK. Todos los importes son `DECIMAL(18,2)` y se suman por concepto, plan, póliza y periodos disjuntos de un mismo rol. La verificación contrasta la proyección con Silver por clave y por total.

| Hecho y PK | Fuente de la fila y enlaces | Medidas aditivas y origen financiero | Atributos y límites |
|---|---|---|---|
| `fact_invoices` · factura · `invoice_id` | R.invoice_reconciliation por factura y póliza | `amount_due` de S.invoices.amount_due y `payment_count` de E04 por factura | `invoice_status`, `collection_state`. El conteo de movimientos sirve en su cabecera y se excluye al contar cobros reales |
| `fact_payments` · cobro · `payment_id` | S.payments.id → `invoice_id` → S.invoices.policy_id | `amount_paid` de S.payments.amount_paid | `payment_method`. Cada cobro ocupa una fila aun si la factura se paga en cuotas |
| `fact_claims` · siniestro · `claim_id` | R.claim_reconciliation con `assessment_id` único en el corte | `estimated_loss` de S.claims. `approved_amount` y `deductible` de S.claim_assessments.approved y deductible por claim_id. `payment_count` de E04 | `claim_status`, `assessment_status` y `settlement_state`. El aprobado ya se concilia directamente con lo pagado. Restarle la franquicia otra vez alteraría la comparación |
| `fact_claim_payments` · liquidación · `claim_payment_id` | S.claim_payments.id → `claim_id` → S.claims.policy_id | `paid_amount` de S.claim_payments.amount | `settlement_method`. Cada fila representa un movimiento registrado, incluso de importe cero |
| `fact_commissions` · comisión · `commission_id` | R.commission_reconciliation con `payment_id`, `invoice_id` y póliza | `commission_amount` de S.commissions.amount | `commission_status`, `link_state`, `amount_state` y `agent_check`. `rate` conserva el entero porcentual de Silver. Es una tasa no aditiva |

Todas las pólizas aportan el plan según S.policies.plan_id. Los estados de conciliación proceden de E04. Identificadores, atributos, tasas, porcentajes y estados son no aditivos. Recalcular los porcentajes desde los conteos de cada conjunto. La proyección evita repetir la base de comisión, el total de cobros en la factura y la suma liquidada en el siniestro.

| Tabla | Rol Gold y campo autorizado en Silver |
|---|---|
| dim_policy | `start_date_key` ← policies.start_date · `end_date_key` ← policies.end_date |
| fact_invoices | `issue_date_key` ← invoices.issue_date · `due_date_key` ← invoices.due_date |
| fact_payments | `payment_date_key` ← payments.date |
| fact_claims | `incident_date_key` ← claims.incident_date · `report_date_key` ← claims.report_date · `assessment_date_key` ← claim_assessments.date |
| fact_claim_payments | `settlement_date_key` ← claim_payments.date |
| fact_commissions | `commission_date_key` ← commissions.date |

Todos los destinos conservan `_silver_fingerprint`, `_reconciliation_fingerprint`, `_ruleset` y `currency_status`. La versión de reglas es `E05-v1`. La clave original y las dos huellas permiten reconstruir la procedencia sin un sello de tiempo variable. La versión física está en el historial Delta.

## Diccionario de indicadores

**Cobertura verificada · 15 de 15 KPI.** Las siete consultas de `12_gold_analytics` cubren K01, K02–K05, K06–K07, K08–K12, K13, K14 y K15 en orden. ChatGPT Web revisó los siete CSV de Databricks y confirmó los agregados del [informe de cierre](gold_review_05.md#resultados-de-las-siete-consultas-analíticas). Los ejemplos mensuales conservan la referencia local previa.

Cada conteo utiliza una fila del grano indicado. Solo K05 y su desglose en K15 usan un denominador. Los importes mantienen dos decimales y la moneda está sin confirmar.

| KPI | Fuente y cálculo | Grano y fecha | Referencia y límite |
|---|---|---|---|
| K01 · Pólizas | `dim_policy`, contar claves | Cartera al corte | 2.667 pólizas de todos los estados. La vigencia requiere definir una fecha de corte |
| K02 · Facturas emitidas | `fact_invoices` con `invoice_status = 'issued'` | Factura por emisión | 33.078, importe 4.212.109,90. La serie mide documentos |
| K03 · Pago completo | K02 con `collection_state = 'FULL'` | Factura por emisión | 30.408. Una factura con cobros fraccionados cuenta una vez |
| K04 · Sin cobro asociado | K02 con `payment_count = 0` | Factura por emisión | 2.670. Determinar mora exige vencimiento, corte y regla de negocio |
| K05 · Tasa de cobro por cantidad | 100 × K03 / K02 con `NULLIF` y cuatro decimales | Misma cohorte de emisión | 91,9282 %. Con cero emitidas se devuelve NULL. Mide cantidad de documentos |
| K06 · Facturación mensual | `fact_invoices`, contar emitidas y sumar `amount_due` | Mes de emisión | 33.078 facturas por 4.212.109,90. Incluye meses sin actividad |

| K07 · Cobros mensuales | `fact_payments`, contar movimientos y sumar `amount_paid` | Mes efectivo de cobro | 30.408 y 3.871.644,85. Puede incluir facturas de otros meses |
| K08 · Reportados | `fact_claims`, contar siniestros | Mes de reporte | 650. Los meses de reporte y de incidente pueden diferir |
| K09 · Aprobados | K08 con `claim_status = 'approved'` | Mes de reporte | 463. Estado observado al corte, fecha de aprobación indeterminada |
| K10 · Denegados | K08 con `claim_status = 'denied'` | Mes de reporte | 113. Clasificación observada al corte |
| K11 · En revisión | K08 con `claim_status = 'under review'` | Mes de reporte | 74. La duración de la revisión queda indeterminada |
| K12 · Aprobados sin liquidación | K09 con `payment_count = 0` | Mes de reporte | 155, incluidos 47 con aprobación de importe cero. La obligación pendiente requiere otra evidencia |
| K13 · Liquidaciones | `fact_claim_payments`, contar movimientos, sumar `paid_amount` y contar ceros | Mes de liquidación | 308 y 339.127,98. Hay 121 movimientos de importe cero. El conteo de siniestros distintos tiene otro grano |
| K14 · Comisiones | `fact_commissions`, contar y sumar `commission_amount` por `commission_status` | Mes de registro y estado | 2.667 por 33.950,11. `paid` 2.457 por 31.250,28 y `pending` 210 por 2.699,83. Se desconoce la fecha efectiva del desembolso |

| K15 · Cartera y actividad por plan | `dim_plan` con agregados independientes de `dim_policy` y los cinco hechos | Una fila por plan en el corte completo | Los cinco planes recomponen los totales del corte. La tasa por plan es NULL con cero emitidas |

K15 presenta plan y categoría, cantidad de pólizas, facturas emitidas, completas y sin pago, porcentaje por cantidad, importe emitido, cantidad e importe de cobros, siniestros reportados y aprobados, cantidad e importe de liquidaciones y comisiones. Para consolidar la tasa se divide el total de facturas completas por el total de emitidas y se multiplica por 100. La agregación previa por proceso conserva el grano de cada movimiento.

Por ejemplo, enero de 2023 registra 76 facturas por 10.256,40 y 27 cobros por 3.841,70. Comparar ambos flujos describe la actividad del mes. Para estudiar la cobranza de ese grupo de facturas se filtran las emisiones de enero y se observa su clasificación al corte.

K06 y K07 incluyen los meses sin actividad del calendario. K08 a K14 devuelven los grupos observados. Un filtro temporal sobre siniestros se aplica por reporte para estados y por liquidación para pagos. El plan de la póliza es el observado en el snapshot.

## Límites de interpretación

- La moneda continúa sin confirmar. `currency_status = UNSPECIFIED`. Los importes conservan su escala de origen. Rentabilidad, prima devengada y siniestralidad actuarial requieren información adicional.
- E04 verificó la tasa porcentual contra la base de cobro. En 1.694 comisiones el redondeo del producto a dos decimales cambia el valor calculado. El indicador describe la escala. Las 2.667 comisiones conservan `agent_check = NOT_EVALUABLE` por falta de identidad del agente.
- La póliza delimita la atribución de los siniestros. Silver registra 863 pólizas sin vehículo y 825 con varios. Vincular por vehículo podría eliminar o multiplicar importes. El análisis llega hasta póliza y plan.
- Las tablas describen una selección de seguros automotores con una evaluación por siniestro. Un nuevo origen, varias evaluaciones o una revisión del snapshot requieren revisar claves, vigencia y aditividad.
