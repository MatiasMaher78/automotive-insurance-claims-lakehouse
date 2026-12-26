-- Databricks notebook source
-- K01 · Cartera representada, sin inferir vigencia a una fecha de corte.
SELECT count(*) AS policy_count
FROM automotive_insurance.gold.dim_policy;

-- COMMAND ----------

-- K02–K05 · Cohorte de emisión. Acotar issue_date_key para seleccionar una cohorte.
-- NULL es la tasa correcta si no hay facturas emitidas.
WITH issued AS (
    SELECT count(*) AS issued_invoices,
           count(CASE WHEN collection_state = 'FULL' THEN 1 END) AS full_invoices,
           count(CASE WHEN payment_count = 0 THEN 1 END) AS without_receipt,
           sum(amount_due) AS issued_amount
    FROM automotive_insurance.gold.fact_invoices
    WHERE invoice_status = 'issued'
)
SELECT issued_invoices, full_invoices, without_receipt, issued_amount,
       CAST(round(100.0000 * full_invoices / nullif(issued_invoices, 0), 4) AS DECIMAL(9,4)) AS full_pct
FROM issued;

-- COMMAND ----------

-- K06–K07 · Cada serie se agrega por su propio evento. Meses sin actividad incluidos.
WITH months AS (
    SELECT DISTINCT year_month FROM automotive_insurance.gold.dim_date
),
billed AS (
    SELECT d.year_month, count(*) AS invoices, sum(i.amount_due) AS billed_amount
    FROM automotive_insurance.gold.fact_invoices i
    JOIN automotive_insurance.gold.dim_date d ON d.date_key = i.issue_date_key
    WHERE i.invoice_status = 'issued'
    GROUP BY d.year_month
),
collected AS (
    SELECT d.year_month, count(*) AS receipts, sum(p.amount_paid) AS received_amount
    FROM automotive_insurance.gold.fact_payments p
    JOIN automotive_insurance.gold.dim_date d ON d.date_key = p.payment_date_key
    GROUP BY d.year_month
)
SELECT m.year_month, coalesce(b.invoices, 0) AS invoices,
       coalesce(b.billed_amount, CAST(0 AS DECIMAL(28,2))) AS billed_amount,
       coalesce(c.receipts, 0) AS receipts,
       coalesce(c.received_amount, CAST(0 AS DECIMAL(28,2))) AS received_amount
FROM months m
LEFT JOIN billed b ON m.year_month = b.year_month
LEFT JOIN collected c ON m.year_month = c.year_month
ORDER BY m.year_month;

-- COMMAND ----------

-- K08–K12 · Estado observado del siniestro por mes de denuncia.
SELECT d.year_month, count(*) AS reported_claims,
       count(CASE WHEN c.claim_status = 'approved' THEN 1 END) AS approved_claims,
       count(CASE WHEN c.claim_status = 'denied' THEN 1 END) AS denied_claims,
       count(CASE WHEN c.claim_status = 'under review' THEN 1 END) AS claims_under_review,
       count(CASE WHEN c.claim_status = 'approved' AND c.payment_count = 0 THEN 1 END) AS approved_without_payment
FROM automotive_insurance.gold.fact_claims c
JOIN automotive_insurance.gold.dim_date d ON d.date_key = c.report_date_key
GROUP BY d.year_month
ORDER BY d.year_month;

-- COMMAND ----------

-- K13 · Liquidaciones registradas. Un movimiento de importe cero sigue contando.
SELECT d.year_month, count(*) AS settlements, sum(cp.paid_amount) AS settled_amount,
       count(CASE WHEN cp.paid_amount = 0 THEN 1 END) AS zero_amount_movements
FROM automotive_insurance.gold.fact_claim_payments cp
JOIN automotive_insurance.gold.dim_date d ON d.date_key = cp.settlement_date_key
GROUP BY d.year_month
ORDER BY d.year_month;

-- COMMAND ----------

-- K14 · Estado informado en el snapshot, agrupado por fecha del registro de comisión.
SELECT d.year_month, c.commission_status, count(*) AS commissions,
       sum(c.commission_amount) AS commission_total
FROM automotive_insurance.gold.fact_commissions c
JOIN automotive_insurance.gold.dim_date d ON d.date_key = c.commission_date_key
GROUP BY d.year_month, c.commission_status
ORDER BY d.year_month, c.commission_status;

-- COMMAND ----------

-- K15 · Una fila por plan. Consolidar cada proceso por separado antes de relacionarlo.
WITH portfolio AS (
    SELECT plan_key, count(*) AS policy_count FROM automotive_insurance.gold.dim_policy GROUP BY plan_key
),
billing AS (
    SELECT plan_key, count(*) AS issued_invoices, sum(amount_due) AS issued_amount,
           count(CASE WHEN collection_state = 'FULL' THEN 1 END) AS full_invoices,
           count(CASE WHEN payment_count = 0 THEN 1 END) AS without_receipt
    FROM automotive_insurance.gold.fact_invoices WHERE invoice_status = 'issued' GROUP BY plan_key
),
receipts AS (
    SELECT plan_key, count(*) AS receipt_count, sum(amount_paid) AS received_amount
    FROM automotive_insurance.gold.fact_payments GROUP BY plan_key
),
incidents AS (
    SELECT plan_key, count(*) AS reported_claims,
           count(CASE WHEN claim_status = 'approved' THEN 1 END) AS approved_claims
    FROM automotive_insurance.gold.fact_claims GROUP BY plan_key
),
disbursements AS (
    SELECT plan_key, count(*) AS settlements, sum(paid_amount) AS settled_amount
    FROM automotive_insurance.gold.fact_claim_payments GROUP BY plan_key
),
fees AS (
    SELECT plan_key, count(*) AS commissions, sum(commission_amount) AS commission_total
    FROM automotive_insurance.gold.fact_commissions GROUP BY plan_key
)
SELECT p.plan_key, p.plan_name, p.category_name, coalesce(a.policy_count, 0) AS policy_count,
       coalesce(b.issued_invoices, 0) AS issued_invoices,
       coalesce(b.full_invoices, 0) AS full_invoices,
       coalesce(b.without_receipt, 0) AS without_receipt,
       CAST(round(100.0000 * b.full_invoices / nullif(b.issued_invoices, 0), 4) AS DECIMAL(9,4)) AS full_pct,
       coalesce(b.issued_amount, CAST(0 AS DECIMAL(28,2))) AS issued_amount,
       coalesce(r.receipt_count, 0) AS receipt_count,
       coalesce(r.received_amount, CAST(0 AS DECIMAL(28,2))) AS received_amount,
       coalesce(c.reported_claims, 0) AS reported_claims,
       coalesce(c.approved_claims, 0) AS approved_claims,
       coalesce(d.settlements, 0) AS settlements,
       coalesce(d.settled_amount, CAST(0 AS DECIMAL(28,2))) AS settled_amount,
       coalesce(f.commissions, 0) AS commissions,
       coalesce(f.commission_total, CAST(0 AS DECIMAL(28,2))) AS commission_total
FROM automotive_insurance.gold.dim_plan p
LEFT JOIN portfolio a ON a.plan_key = p.plan_key
LEFT JOIN billing b ON b.plan_key = p.plan_key
LEFT JOIN receipts r ON r.plan_key = p.plan_key
LEFT JOIN incidents c ON c.plan_key = p.plan_key
LEFT JOIN disbursements d ON d.plan_key = p.plan_key
LEFT JOIN fees f ON f.plan_key = p.plan_key
ORDER BY p.plan_key;
