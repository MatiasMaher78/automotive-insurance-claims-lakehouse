# Databricks notebook source
# MAGIC %md
# MAGIC # E04 · Conciliaciones sobre Silver
# MAGIC Sentencias de lectura. Cada consulta parte de la clave del documento de cabecera.

# COMMAND ----------

INVOICE_SQL = """
WITH receipts AS (
    SELECT invoice_id, count(*) AS payment_count,
           sum(amount_paid) AS collected_amount,
           min(date) AS first_payment_date, max(date) AS last_payment_date
    FROM {silver}.payments GROUP BY invoice_id
),
billing AS (
    SELECT i.id AS invoice_id, i.policy_id, i.status AS invoice_status,
           i.issue_date, i.due_date, i.amount_due, i.amount_due <> p.premium AS premium_mismatch,
           coalesce(r.payment_count, 0) AS payment_count,
           coalesce(r.collected_amount, CAST(0 AS DECIMAL(28,2))) AS collected_amount,
           r.first_payment_date, r.last_payment_date
    FROM {silver}.invoices i
    LEFT JOIN receipts r ON r.invoice_id = i.id
    LEFT JOIN {silver}.policies p ON p.id = i.policy_id
)
SELECT b.*,
       amount_due - collected_amount AS balance_difference,
       CASE WHEN payment_count = 0 THEN 'NO_PAYMENT'
            WHEN collected_amount = amount_due THEN 'FULL'
            WHEN collected_amount > amount_due THEN 'EXCESS'
            WHEN collected_amount > 0 THEN 'PARTIAL'
            WHEN collected_amount = 0 THEN 'ZERO_RECEIPT'
            ELSE 'NEGATIVE_TOTAL' END AS collection_state,
       due_date <> date_add(issue_date, 30) AS term_mismatch,
       CASE WHEN payment_count > 0
            THEN first_payment_date < issue_date OR last_payment_date > due_date END AS outside_window
FROM billing b
"""

# COMMAND ----------

CLAIM_SQL = """
WITH settlements AS (
    SELECT claim_id, count(*) AS payment_count, sum(amount) AS paid_amount,
           min(date) AS first_payment_date, max(date) AS last_payment_date
    FROM {silver}.claim_payments GROUP BY claim_id
),
decisions AS (
    SELECT c.id AS claim_id, c.policy_id, c.status AS claim_status,
           c.incident_date, c.report_date, c.estimated_loss,
           a.id AS assessment_id, a.status AS assessment_status, a.date AS assessment_date,
           a.approved AS approved_amount, a.deductible,
           coalesce(s.payment_count, 0) AS payment_count,
           coalesce(s.paid_amount, CAST(0 AS DECIMAL(28,2))) AS paid_amount,
           s.first_payment_date, s.last_payment_date,
           CASE WHEN c.status = 'under review' THEN 'pending' ELSE c.status END
             <> a.status AS decision_mismatch,
           (a.approved < 0 OR a.approved > c.estimated_loss
             OR (c.status <> 'approved' AND a.approved <> 0)) AS invalid_approval,
           (c.report_date < c.incident_date OR a.date <= c.report_date) AS chronology_mismatch
    FROM {silver}.claims c
    LEFT JOIN {silver}.claim_assessments a ON a.claim_id = c.id
    LEFT JOIN settlements s ON s.claim_id = c.id
)
SELECT d.*,
       CASE WHEN claim_status = 'approved' AND assessment_status = 'approved'
                  AND NOT invalid_approval AND payment_count > 0
            THEN approved_amount - paid_amount END AS approval_difference,
       CASE WHEN claim_status <> 'approved' AND payment_count > 0 THEN 'PAYMENT_NOT_APPROVED'
            WHEN assessment_id IS NULL OR decision_mismatch OR invalid_approval THEN 'NOT_EVALUABLE'
            WHEN claim_status <> 'approved' THEN 'NO_APPROVAL'
            WHEN payment_count = 0 THEN 'APPROVED_WITHOUT_PAYMENT'
            WHEN paid_amount = approved_amount THEN 'MATCHED'
            WHEN paid_amount < approved_amount THEN 'BELOW_APPROVED'
            ELSE 'ABOVE_APPROVED' END AS settlement_state,
       CASE WHEN payment_count > 0 THEN first_payment_date < assessment_date END AS payment_before_assessment
FROM decisions d
"""

# COMMAND ----------

# SQL publicado por el proveedor, regla de comisiones. La división preserva seis decimales.
RATE_EXPRESSION = "p.amount_paid * CAST(c.rate AS DECIMAL(10,0)) / CAST(100 AS DECIMAL(3,0))"

COMMISSION_SQL = """
WITH linked AS (
    SELECT c.id AS commission_id, c.policy_id, c.payment_id, c.status AS commission_status,
           c.date AS commission_date, c.amount AS commission_amount, c.rate,
           count(*) OVER (PARTITION BY c.payment_id) AS commissions_on_payment,
           p.invoice_id, p.date AS payment_date, p.amount_paid AS payment_base,
           i.policy_id AS invoice_policy_id,
           CASE WHEN p.id IS NULL THEN 'MISSING_PAYMENT'
                WHEN i.id IS NULL THEN 'MISSING_INVOICE'
                WHEN sold.id IS NULL OR billed.id IS NULL THEN 'MISSING_POLICY'
                WHEN i.policy_id <> c.policy_id THEN 'POLICY_MISMATCH'
                ELSE 'MATCHED' END AS link_state,
           CASE WHEN p.id IS NOT NULL THEN c.date < p.date END AS commission_before_payment,
           {rate_expression} AS raw_calculation
    FROM {silver}.commissions c
    LEFT JOIN {silver}.payments p ON p.id = c.payment_id
    LEFT JOIN {silver}.invoices i ON i.id = p.invoice_id
    LEFT JOIN {silver}.policies sold ON sold.id = c.policy_id
    LEFT JOIN {silver}.policies billed ON billed.id = i.policy_id
),
priced AS (
    SELECT commission_id, policy_id, payment_id, commission_status, commission_date,
           commission_amount, rate, commissions_on_payment, invoice_id, payment_date, payment_base, invoice_policy_id,
           link_state, commission_before_payment,
           CASE WHEN link_state = 'MATCHED' THEN raw_calculation END AS unrounded_amount,
           CASE WHEN link_state = 'MATCHED'
                THEN CAST(round(raw_calculation, 2) AS DECIMAL(28,2)) END AS expected_amount
    FROM linked
)
SELECT f.*, commission_amount - expected_amount AS commission_difference,
       CASE WHEN expected_amount IS NULL OR commission_amount IS NULL THEN 'NOT_EVALUABLE'
            WHEN commission_amount = expected_amount THEN 'MATCHED'
            WHEN commission_amount < expected_amount THEN 'BELOW_EXPECTED'
            ELSE 'ABOVE_EXPECTED' END AS amount_state,
       'NOT_EVALUABLE' AS agent_check
FROM priced f
""".replace("{rate_expression}", RATE_EXPRESSION)


# COMMAND ----------

# Clave de destino, origen principal, consulta y controles de conservación independientes.
# Cada par compara la suma de un campo original con su representación a grano de destino.
OUTPUTS = {
    "invoice_reconciliation": ("invoice_id", "invoices", INVOICE_SQL, {
        "amount_due": ("invoices", "amount_due"),
        "collected_amount": ("payments", "amount_paid"),
    }),
    "claim_reconciliation": ("claim_id", "claims", CLAIM_SQL, {
        "estimated_loss": ("claims", "estimated_loss"),
        "approved_amount": ("claim_assessments", "approved"),
        "deductible": ("claim_assessments", "deductible"),
        "paid_amount": ("claim_payments", "amount"),
    }),
    "commission_reconciliation": ("commission_id", "commissions", COMMISSION_SQL, {
        "commission_amount": ("commissions", "amount"),
    }),
}
