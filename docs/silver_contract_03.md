# Silver · Contrato por columna de la instantánea Auto

**E03 · PASS en Databricks Free Edition.** Esta especificación corresponde a la versión 0 de las diez tablas administradas Delta de `automotive_insurance.bronze`. La proyección conserva nombres y orden en `automotive_insurance.silver`. El [informe técnico](silver_review_03.md) describe la matriz de controles, el preflight y la recuperación.

## Decisiones y límites previos al tipado

- **Obligatoriedad.** El informe de E01 y la inspección de los diez CSV muestran valores presentes en las 55 columnas. La exigencia de presencia se limita al snapshot aprobado. La columna «Admite NULL» describe una comprobación sobre los datos. El esquema físico de CTAS puede admitir nulos.
- **Semántica.** `claim_assessments.approved` es un importe. El estado de aprobación reside en `claims.status`. `commissions.rate` se conserva en unidades enteras de origen, con valores observados de 5 a 15. La unidad, la base de aplicación y la moneda quedan por confirmar. `vehicles.year` se conserva como año entero, sin límites de negocio inferidos. Se admiten pagos cero presentes en la fuente.
- **Precisión monetaria.** Los doce campos del cuadro de importes tienen de 0 a 2 decimales y el máximo observado es 250.000. Se adopta el `DecimalType(18, 2)` de E01: dos posiciones fraccionarias para centésimos y 16 enteras de capacidad común para primas, coberturas y pérdidas. El mayor valor necesita seis posiciones enteras. El margen evita ajustar la precisión a los máximos de la muestra. El contrato rechaza cualquier escala mayor a 2 antes de aceptar el resultado del cast, incluso ceros excedentes. No se redondea ni se recalcula un importe.
- **Identificadores.** Los ID técnicos llegan como dígitos ASCII canónicos sin prefijos, signos o ceros iniciales observados. Se exige ida y vuelta exacta para IDs, año, tasa y fechas. Los límites son los del tipo del manifiesto. La PK corresponde a `id` dentro de cada tabla. Una FK permite repetición y debe encontrar su padre.
- **Categorías.** La fuente v2 utilizó los vocabularios de `prepare_auto.DOMAINS`. Son contratos de esta edición y selección, no taxonomías universales. Se compara el texto exacto. No se normalizan espacios, mayúsculas ni acentos. Las fechas se conservan como días civiles. Se mantienen franquicia e importe aprobado separados.

## Reglas de lectura

| Código | Formato de origen | Regla de aceptación | Tipo explícito de Spark |
|---|---|---|---|
| K | Dígitos ASCII canónicos | `try_cast` válido, representación decimal idéntica, PK única o FK existente | `LongType()` |
| I | Dígitos ASCII canónicos | `try_cast` dentro de rango y representación idéntica | `IntegerType()` |
| D | `yyyy-MM-dd` | Día de calendario válido e ida y vuelta exacta | `DateType()` |
| M | `-?[0-9]{1,16}(?:\.[0-9]{1,2})?` | Coincidencia total, cast decimal válido y exacto | `DecimalType(18, 2)` |
| T | Texto de catálogo | Coincidencia literal con el dominio indicado abajo | `StringType()` |

Todas las filas de la matriz tienen severidad **ERROR** para nulidad, valor vacío, tipo, formato y clave aplicable. Las columnas proceden de `reports/insurance_v2_100k.json` y se contrastaron con `00_bronze_contract.FILES` y las cabeceras preparadas. `BIGINT`, `INT`, `DATE` y `DECIMAL(18,2)` son los tipos que recibe Spark en `try_cast`. La selección de STRING es directa.

## 55 columnas de negocio

| Tabla | Columna | Bronze | Silver | Admite NULL | Clave o referencia | Formato y regla | Severidad |
|---|---|---|---|---|---|---|---|
| `policy_categories` | `id` | STRING | `BIGINT` | No | PK | K | ERROR |
| `policy_categories` | `name` | STRING | `STRING` | No | — | T | ERROR |
| `policy_plans` | `id` | STRING | `BIGINT` | No | PK | K | ERROR |
| `policy_plans` | `category_id` | STRING | `BIGINT` | No | FK → `policy_categories.id` | K | ERROR |
| `policy_plans` | `name` | STRING | `STRING` | No | — | T | ERROR |
| `policy_plans` | `max_coverage` | STRING | `DECIMAL(18,2)` | No | — | M | ERROR |
| `policy_plans` | `min_premium` | STRING | `DECIMAL(18,2)` | No | — | M | ERROR |
| `policies` | `id` | STRING | `BIGINT` | No | PK | K | ERROR |
| `policies` | `plan_id` | STRING | `BIGINT` | No | FK → `policy_plans.id` | K | ERROR |
| `policies` | `coverage` | STRING | `DECIMAL(18,2)` | No | — | M | ERROR |
| `policies` | `premium` | STRING | `DECIMAL(18,2)` | No | — | M | ERROR |
| `policies` | `start_date` | STRING | `DATE` | No | — | D | ERROR |
| `policies` | `end_date` | STRING | `DATE` | No | — | D | ERROR |
| `policies` | `status` | STRING | `STRING` | No | — | T | ERROR |
| `vehicles` | `id` | STRING | `BIGINT` | No | PK | K | ERROR |
| `vehicles` | `policy_id` | STRING | `BIGINT` | No | FK → `policies.id` | K | ERROR |
| `vehicles` | `make` | STRING | `STRING` | No | — | T | ERROR |
| `vehicles` | `model` | STRING | `STRING` | No | — | T | ERROR |
| `vehicles` | `year` | STRING | `INT` | No | — | I | ERROR |
| `vehicles` | `value` | STRING | `DECIMAL(18,2)` | No | — | M | ERROR |
| `invoices` | `id` | STRING | `BIGINT` | No | PK | K | ERROR |
| `invoices` | `policy_id` | STRING | `BIGINT` | No | FK → `policies.id` | K | ERROR |
| `invoices` | `amount_due` | STRING | `DECIMAL(18,2)` | No | — | M | ERROR |
| `invoices` | `issue_date` | STRING | `DATE` | No | — | D | ERROR |
| `invoices` | `due_date` | STRING | `DATE` | No | — | D | ERROR |
| `invoices` | `status` | STRING | `STRING` | No | — | T | ERROR |
| `payments` | `id` | STRING | `BIGINT` | No | PK | K | ERROR |
| `payments` | `invoice_id` | STRING | `BIGINT` | No | FK → `invoices.id` | K | ERROR |
| `payments` | `amount_paid` | STRING | `DECIMAL(18,2)` | No | — | M | ERROR |
| `payments` | `date` | STRING | `DATE` | No | — | D | ERROR |
| `payments` | `method` | STRING | `STRING` | No | — | T | ERROR |
| `commissions` | `id` | STRING | `BIGINT` | No | PK | K | ERROR |
| `commissions` | `policy_id` | STRING | `BIGINT` | No | FK → `policies.id` | K | ERROR |
| `commissions` | `payment_id` | STRING | `BIGINT` | No | FK → `payments.id` | K | ERROR |
| `commissions` | `amount` | STRING | `DECIMAL(18,2)` | No | — | M | ERROR |
| `commissions` | `date` | STRING | `DATE` | No | — | D | ERROR |
| `commissions` | `rate` | STRING | `INT` | No | — | I | ERROR |
| `commissions` | `status` | STRING | `STRING` | No | — | T | ERROR |
| `claims` | `id` | STRING | `BIGINT` | No | PK | K | ERROR |
| `claims` | `policy_id` | STRING | `BIGINT` | No | FK → `policies.id` | K | ERROR |
| `claims` | `estimated_loss` | STRING | `DECIMAL(18,2)` | No | — | M | ERROR |
| `claims` | `incident_date` | STRING | `DATE` | No | — | D | ERROR |
| `claims` | `report_date` | STRING | `DATE` | No | — | D | ERROR |
| `claims` | `status` | STRING | `STRING` | No | — | T | ERROR |
| `claim_assessments` | `id` | STRING | `BIGINT` | No | PK | K | ERROR |
| `claim_assessments` | `claim_id` | STRING | `BIGINT` | No | FK → `claims.id` | K | ERROR |
| `claim_assessments` | `approved` | STRING | `DECIMAL(18,2)` | No | — | M | ERROR |
| `claim_assessments` | `date` | STRING | `DATE` | No | — | D | ERROR |
| `claim_assessments` | `deductible` | STRING | `DECIMAL(18,2)` | No | — | M | ERROR |
| `claim_assessments` | `status` | STRING | `STRING` | No | — | T | ERROR |
| `claim_payments` | `id` | STRING | `BIGINT` | No | PK | K | ERROR |
| `claim_payments` | `claim_id` | STRING | `BIGINT` | No | FK → `claims.id` | K | ERROR |
| `claim_payments` | `amount` | STRING | `DECIMAL(18,2)` | No | — | M | ERROR |
| `claim_payments` | `date` | STRING | `DATE` | No | — | D | ERROR |
| `claim_payments` | `method` | STRING | `STRING` | No | — | T | ERROR |

## Evidencia monetaria local

Valores de la selección preparada. El mínimo y máximo sirven para justificar la representación. Nunca se usan como límites de aceptación.

| Campo | Mínimo | Máximo | Máxima escala observada |
|---|---:|---:|---:|
| `policy_plans.max_coverage` | 20000 | 250000 | 0 |
| `policy_plans.min_premium` | 35 | 160 | 0 |
| `policies.coverage` | 4200 | 247500 | 0 |
| `policies.premium` | 35 | 400 | 2 |
| `vehicles.value` | 4000.03 | 84919.15 | 2 |
| `invoices.amount_due` | 35 | 400 | 2 |
| `payments.amount_paid` | 35 | 400 | 2 |
| `commissions.amount` | 1.89 | 56 | 2 |
| `claims.estimated_loss` | 56 | 20700 | 1 |
| `claim_assessments.approved` | 0 | 12748 | 2 |
| `claim_assessments.deductible` | 500 | 500 | 0 |
| `claim_payments.amount` | 0 | 12748 | 2 |

## Dominios de texto de E01

| Campo | Valores admitidos |
|---|---|
| `policy_categories.name` | `Auto` |
| `policy_plans.name` | `Auto Basic`, `Auto Plus`, `Auto Premier`, `Auto Standard`, `Motorcycle` |
| `vehicles.make` | `BMW`, `Chevrolet`, `Ford`, `Honda`, `Hyundai`, `Jeep`, `Kia`, `Mazda`, `Nissan`, `Subaru`, `Tesla`, `Toyota` |
| `vehicles.model` | `Coupe`, `Hatchback`, `Minivan`, `Pickup`, `SUV`, `Sedan` |
| `policies.status` | `issued` |
| `invoices.status` | `issued` |
| `payments.method` | `bank transfer`, `card`, `check`, `direct debit` |
| `commissions.status` | `paid`, `pending` |
| `claims.status` | `approved`, `denied`, `under review` |
| `claim_assessments.status` | `approved`, `denied`, `pending` |
| `claim_payments.method` | `bank transfer`, `check` |

## Procedencia en cada tabla

Se conservan las tres columnas técnicas de Bronze en la misma posición relativa. Se comparan junto con las columnas de negocio por fila y con multiplicidad.

| Columna | Bronze → Silver | Admite NULL | Regla | Severidad |
|---|---|---|---|---|
| `_source_file` | STRING → STRING | No | Igualdad con la ruta de `file_path(table)` | ERROR |
| `_source_sha256` | STRING → STRING | No | Huella de 64 caracteres hexadecimales igual a `FILES[table]` | ERROR |
| `_ingested_at` | TIMESTAMP → TIMESTAMP | No | Un único instante por tabla, no futuro, copiado sin regeneración | ERROR |

Los estados de procedencia se comprueban contra el contrato E02. La identidad de la tabla Delta, la versión y el contenido fijado vinculan esta entrega con Bronze. Un origen futuro con valores opcionales, otra escala o nuevas categorías necesita revisión explícita del contrato.
