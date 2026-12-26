# E04 · Contrato de conciliación financiera

**PASS · Entregable 04 validado en Databricks.** [Informe de cierre, pruebas locales y evidencia remota](financial_review_04.md) · [Consultas de negocio](../notebooks/06_reconciliation_queries.py) · [Controles PySpark](../notebooks/06_reconciliation_controls.py)

## Evidencia y alcance de las comparaciones

Fuente: [Insurance Sample Database, reglas de consistencia](https://databasesample.com/datasets/insurance-sample-database), versión 2, edición 100K, selección Auto y [contrato Silver](silver_contract_03.md). Se utiliza el SQL detallado de «Rules the data keeps», publicado para los tres tamaños, para interpretar las columnas. En caso de ambigüedad del resumen prevalece el control SQL que se puede reproducir. Los resultados sobre los CSV locales se distinguen de las afirmaciones del proveedor. Las pruebas no crean eventos de negocio en el proyecto.

**Moneda.** Los campos de Silver y las reglas revisadas no identifican la moneda. `currency_status = 'UNSPECIFIED'` en las tres tablas. Se opera en unidades nominales del simulador solo entre magnitudes relacionadas por su SQL: una factura y sus cobros, un aprobado y sus pagos, una comisión y su base. Los controles de sumas contrastan un campo consigo mismo a ambos lados de la transformación. Evitar conversiones de moneda, agregaciones entre dominios, atribuciones por vehículo o inferencias de deuda exigible. Los dos decimales expresan la resolución del archivo.

**Porcentaje.** La regla del proveedor compara el importe de la comisión con el pago relacionado multiplicado por `commissions.rate` y dividido por 100, redondeado a dos posiciones. La tasa permanece como entero en puntos porcentuales del pago. La regla se corroboró también con Decimal sobre la selección local. Usar únicamente la base de ese cobro. Las referencias a los agentes se excluyeron de Silver en E01, por lo que la identidad del agente y la validez de su tarifa contractual son **no evaluables**.

**Siniestro.** `estimated_loss` representa una estimación de pérdida. La proyección carece de un campo de importe reclamado explícito o una valoración pericial bruta. La evaluación conserva `approved` y `deductible`. El proveedor limita el aprobado a la estimación, lo exige en cero para siniestros sin aprobación y compara cada indemnización directamente con el aprobado. No publica una proporción exacta universal para obtener el bruto. El pago agregado contra el aprobado es un control de este proyecto para soportar varios movimientos. Se conserva el número de pagos para distinguir esa extensión del caso publicado.

## Matriz de reglas

**P** identifica una regla publicada. **O** identifica una observación restringida al snapshot. **D** identifica una decisión de ingeniería de esta entrega. **ERROR** detiene la publicación por una falla técnica. **DISCREPANCY** señala importes, enlaces o estados contradictorios que requieren revisión. **WARNING** señala situaciones descriptivas. **INFO** registra resultados compatibles o ausencias observables. **NOT_EVALUABLE** identifica una prueba sin evidencia suficiente. Los hallazgos de negocio se conservan en sus propias columnas. La severidad se interpreta mediante esta matriz. Un error estructural puede impedir llegar al estado de negocio.

| Regla | Grano y condición | Cálculo o señal | Evidencia y tratamiento |
|---|---|---|---|
| T01 | 10 tablas Silver | Delta gestionada, esquema E03, PK presentes y únicas, conteos y huella exactos | E03 · ERROR |
| T02 | Cada referencia | Validación de las diez FK por antiunión y campos de negocio presentes | E03 · ERROR |
| T03 | Cada siniestro | Una evaluación por clave. Igualdad de cardinalidad, hijos y padres distintos con FK válida | O E01 · ERROR si falta o hay varias. Evita sumar decisiones sucesivas |
| T04 | Cada salida | Igualdad de claves con multiplicidad y conservación de las siete sumas por separado. Se conservan además todos los movimientos contados | D · ERROR |
| T05 | Tabla ya creada | Tipos y columnas ordenadas, multiconjunto completo de filas idéntico a la proyección, recuento e historial estable | D · ERROR |
| F01 | Factura | Agrupar `payments` por `invoice_id`. Sumar `amount_paid` y contar filas antes del LEFT JOIN | D · El proveedor define un pago por el total de la cuota. Varios cobros se agregan para detectar particiones y excesos |
| F02 | Factura | `balance_difference = amount_due − collected_amount`. Positivo si queda importe sin contrapartida y negativo si hay exceso | D · Diferencia exacta dentro del documento. La falta de cobro no implica mora |
| F03 | Factura | `NO_PAYMENT` si el conteo es cero. Con cobros, `FULL` si iguales, `EXCESS` si superan lo facturado, `PARTIAL` si el total es positivo e inferior. `ZERO_RECEIPT` si suma cero con cuota positiva. `NEGATIVE_TOTAL` para neto negativo con cuota positiva | P + D · Ausencia y coincidencia son INFO. Parcial, exceso o total anómalo son DISCREPANCY con respecto a la regla de pago completo. Más de un cobro es WARNING incluso si iguala el total |
| F04 | Factura y póliza | Comparar cuota con prima, vencimiento con emisión más 30 días y fechas extremas de cobro con el intervalo inclusivo emisión–vencimiento | P · Diferencia de prima DISCREPANCY. Plazo o fechas atípicas WARNING. `issued` permanece como estado original |
| S01 | Siniestro | `claim_payments` agregado por `claim_id` antes de asociar cabecera y evaluación. Mantener conteos y fechas extremas | D · Evita multiplicar el aprobado y la franquicia. Varios movimientos generan WARNING |
| S02 | Siniestro y evaluación | `under review` se corresponde con `pending`. El resto conserva estado. Controlar aprobado entre cero y pérdida estimada, y cero si falta aprobación | P · DISCREPANCY ante decisión contradictoria, aprobado inválido o pago sin aprobación |
| S03 | Aprobado válido con pago | `approval_difference = approved_amount − paid_amount`. Comparar sin volver a aplicar franquicia | P + D · `MATCHED` INFO. `BELOW_APPROVED` y `ABOVE_APPROVED` son DISCREPANCY. La cifra aprobada se preserva aunque no haya pago |
| S04 | Siniestro sin pago | `APPROVED_WITHOUT_PAYMENT` y `NO_APPROVAL` conservan una fila. El diferencial es NULL si no se puede contrastar un pago | O + D · INFO. Distinguir movimientos por importe cero de ausencia de movimientos. No imputar vencimiento, fraude, deuda ni reserva |
| S05 | Fechas y excepciones | Reporte anterior al incidente o evaluación hasta el día del reporte inclusive. El pago anterior a la evaluación se registra por separado | P para incidente, reporte y evaluación. D para cronología del pago, WARNING. `PAYMENT_NOT_APPROVED` prioriza la excepción. `NOT_EVALUABLE` conserva la incertidumbre sobre la comparación |
| C01 | Comisión | `commissions.payment_id → payments.id → payments.invoice_id → invoices.id`. Contrastar póliza de factura y comisión con los dos ID de póliza | P · `POLICY_MISMATCH` es DISCREPANCY. El control de FK de Silver bloquea huérfanos. El SQL defensivo distingue enlace ausente en pruebas aisladas |
| C02 | Comisión vinculada | `unrounded_amount = payments.amount_paid × rate / 100`. `expected_amount = round(unrounded_amount, 2)`. `commission_difference = commission_amount − expected_amount` | P · `MATCHED` INFO, `BELOW_EXPECTED` y `ABOVE_EXPECTED` DISCREPANCY. Se evalúan tanto `paid` como `pending`. El estado original no prueba una transferencia de dinero |
| C03 | Comisión sin base atribuible | Si el vínculo es inválido, importe esperado y diferencia son NULL y `amount_state = NOT_EVALUABLE`. El campo original y la tasa permanecen | D · NOT_EVALUABLE. La falta de importe por desborde en un vínculo válido es ERROR |
| C04 | Fechas, repetición y agente | Fecha de comisión anterior al pago, comisiones sobre el mismo pago, agente vendedor | P · fecha anterior WARNING. D · base compartida INFO, no sumar sus copias. Agente NOT_EVALUABLE por proyección |
| R01 | Referencia aprobada | 155 siniestros aprobados sin pago y 308 aprobados con pago agregado igual al aprobado, incluido cero | E01/E03 · INFO para el hallazgo. ERROR de regresión si se pierde esa evidencia en la misma instantánea fijada |

### Granularidad y relaciones

| Tabla comparada | Cardinalidad local observada | Garantía de diseño |
|---|---|---|
| Factura → cobro | 2.670 con cero, 30.408 con uno | CTE por factura, LEFT JOIN al agregado y póliza con PK única |
| Siniestro → evaluación | 650 con una | Comprobar unicidad y cobertura antes de unir |
| Siniestro → indemnización | 342 con cero, 308 con una | Agregar por siniestro. Mantener movimientos de importe cero |
| Cobro → comisión | 27.741 con cero, 2.667 con una | Partir de la comisión. Pago, factura y póliza por PK comprobada. Base por comisión no aditiva |

`invoices.status` y `policies.status` solo contienen `issued` en esta selección. `payments` y `claim_payments` tienen fecha y método, sin columna de estado. `claims.status` contiene `approved`, `denied` y `under review`. El estado del pago se deriva de la presencia de filas y de la comparación nominal. Los cobros y las indemnizaciones tienen finalidades distintas. Los chequeos monetarios omiten vehículos y referencias personales.

### Precisión y signos

Todos los campos monetarios de origen son `DECIMAL(18,2)`. Se usan `SUM` con `DECIMAL(28,2)` para movimientos, cero decimal explícito solo en ausencia de movimientos y diferencias `DECIMAL(29,2)`. Se conserva el conteo incluso si la suma es cero. El saldo de factura incluye las facturas sin cobro. El diferencial del siniestro solo existe cuando se ha observado al menos un pago y la aprobación es interpretable. Los importes financieros no utilizan coma flotante, redondeo previo a la comparación ni tolerancias.

El producto de `DECIMAL(18,2)` y `DECIMAL(10,0)` tiene tipo `DECIMAL(29,2)`. La división por `DECIMAL(3,0)` permite `DECIMAL(33,6)`. La escala matemática necesaria es como máximo cuatro. Se conserva el valor previo al redondeo y se aplica la única regla de redondeo documentada, por comisión, a dos decimales. El resultado se representa como `DECIMAL(28,2)`. La diferencia conserva el signo observado menos esperado. El esquema se comprueba antes del CTAS. Las sumas de control se comparan como decimales exactos a la escala de los operandos. Los totales representan unidades nominales del dataset.

## Esquemas validados

Las tres tablas se ubican en `automotive_insurance.reconciliation`. La clave es lógica, comprobada por igualdad multiconjunto con el ID padre. Los campos temporales conservan la fecha de calendario. Los primeros y últimos movimientos se dejan en NULL cuando no hay filas. Los indicadores de comparación temporal con un pago pueden ser NULL si ese pago falta.

### `invoice_reconciliation`

Una fila por factura. Clave `invoice_id` derivada de `invoices.id`. El estado fuente se conserva en `invoice_status`.

| Tipo lógico | Columnas antes de añadir la evidencia común |
|---|---|
| `BIGINT` | `invoice_id`, `policy_id`, `payment_count` |
| `STRING` | `invoice_status`, `collection_state` |
| `DATE` | `issue_date`, `due_date`, `first_payment_date`, `last_payment_date` |
| `DECIMAL(18,2)` | `amount_due` |
| `BOOLEAN` | `premium_mismatch`, `term_mismatch`, `outside_window` |
| `DECIMAL(28,2)` | `collected_amount` |
| `DECIMAL(29,2)` | `balance_difference` |

### `claim_reconciliation`

Una fila por siniestro. Clave `claim_id` derivada de `claims.id`. El estado fuente se conserva en `claim_status`.

| Tipo lógico | Columnas antes de añadir la evidencia común |
|---|---|
| `BIGINT` | `claim_id`, `policy_id`, `assessment_id`, `payment_count` |
| `STRING` | `claim_status`, `assessment_status`, `settlement_state` |
| `DATE` | `incident_date`, `report_date`, `assessment_date`, `first_payment_date`, `last_payment_date` |
| `DECIMAL(18,2)` | `estimated_loss`, `approved_amount`, `deductible` |
| `DECIMAL(28,2)` | `paid_amount` |
| `BOOLEAN` | `decision_mismatch`, `invalid_approval`, `chronology_mismatch`, `payment_before_assessment` |
| `DECIMAL(29,2)` | `approval_difference` |

### `commission_reconciliation`

Una fila por comisión. Clave `commission_id` derivada de `commissions.id`. El estado fuente se conserva en `commission_status`.

| Tipo lógico | Columnas antes de añadir la evidencia común |
|---|---|
| `BIGINT` | `commission_id`, `policy_id`, `payment_id`, `commissions_on_payment`, `invoice_id`, `invoice_policy_id` |
| `STRING` | `commission_status`, `link_state`, `amount_state`, `agent_check` |
| `DATE` | `commission_date`, `payment_date` |
| `DECIMAL(18,2)` | `commission_amount`, `payment_base` |
| `INT` | `rate` |
| `BOOLEAN` | `commission_before_payment` |
| `DECIMAL(33,6)` | `unrounded_amount` |
| `DECIMAL(28,2)` | `expected_amount` |
| `DECIMAL(29,2)` | `commission_difference` |

### Evidencia común a las tres tablas

| Campo | Tipo | Contenido |
|---|---|---|
| `_silver_fingerprint` | STRING | Huella E03 aprobada. La tabla de salida y su clave remiten al ID de cabecera en Silver |
| `_ruleset` | STRING | `E04-v1`. Incrementar solo después de revisar un cambio de reglas |
| `currency_status` | STRING | `UNSPECIFIED`. Indica desconocimiento de la unidad monetaria |

La clave primaria identifica el registro padre dentro de la versión aprobada. Los IDs de factura y siniestro permiten recuperar los movimientos originales en Silver sin exponerlos como listas. En comisiones se conserva el encadenamiento de pago y factura. Ruta de origen, hash por archivo e instante de ingesta se consultan en Silver por las claves de la fila o del grupo. La huella Delta identifica estados, no es un hash de importes. Los valores de procedencia son deterministas entre ejecuciones.

## Interpretación del indicador de redondeo

`COMMISSION_SCALE_CHANGED` cuenta las filas en las que `unrounded_amount != expected_amount` devuelve verdadero. Ambos valores se calculan sobre el mismo cobro enlazado. Un cambio de representación que conserva el valor, como pasar de `3.500000` a `3.50`, queda fuera del conteo. Un resultado nulo también queda fuera. El control de 06 registró 1.694 cambios numéricos en Databricks. El control de exactitud se expresa por separado en `amount_state`. Las 2.667 comisiones cumplieron la comparación con el esperado redondeado. El [informe](financial_review_04.md) documenta la evidencia y el límite de verificación del agente.

## Fuentes y alcance documental

- [Insurance Sample Database, sección «Rules the data keeps»](https://databasesample.com/datasets/insurance-sample-database). Reglas SQL de cuotas y pagos, comisión asociada, decisión pericial y comparación de indemnizaciones. Vale para esta base sintética y la edición declarada. Falta una declaración de moneda y un campo que permita validar al agente. Las reglas de comisiones se aplican a los importes registrados tanto pendientes como pagados, sin deducir una fecha real de liquidación.
- [PostgreSQL, funciones numéricas](https://www.postgresql.org/docs/current/functions-math.html) y [ROUND en Databricks](https://docs.databricks.com/aws/en/sql/language-manual/functions/round). Para valores decimales se resuelven los empates alejándose de cero, equivalente al `ROUND_HALF_UP` de las pruebas. [SUM en Databricks](https://docs.databricks.com/aws/en/sql/language-manual/functions/sum) amplía en diez los dígitos de precisión para importes `DECIMAL(18,2)`.
- [Cierre Silver](silver_review_03.md) y [contrato](silver_contract_03.md). Las incertidumbres que quedaron abiertas en E03 se conservan como antecedente. La regla publicada resuelve la unidad de tasa para la comprobación sintética. Su correspondencia contractual fuera de esta base sigue pendiente.
