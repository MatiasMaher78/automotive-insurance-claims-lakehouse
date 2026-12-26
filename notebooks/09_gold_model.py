# Databricks notebook source
# MAGIC %md
# MAGIC # E05 · Modelo dimensional de la selección Auto
# MAGIC Definiciones de solo lectura. Una clave por documento o movimiento de origen.

# COMMAND ----------

SILVER_05 = "091a01771d3820116a31b75086b0535b173aa88cdeac75a6a5a53f695f1b7bf1"
RECON_05 = "f5ef8ab8020b7971dc7fcb567b11bdee2ff1d4b2208ae926a06302809c80d442"
ROWS_05 = {
    "dim_date": 1277,
    "dim_plan": 5,
    "dim_policy": 2667,
    "fact_invoices": 33078,
    "fact_payments": 30408,
    "fact_claims": 650,
    "fact_claim_payments": 308,
    "fact_commissions": 2667,
}

# Origen de la clave, PK original y campos monetarios conservados al mismo grano.
# Las tres cabeceras conciliadas están en reconciliation. Los cobros y pagos están en Silver.
RECON_PARENTS = {"invoice_reconciliation", "claim_reconciliation", "commission_reconciliation"}
GRAINS = {
    "dim_plan": ("policy_plans", "id", "plan_key"),
    "dim_policy": ("policies", "id", "policy_key"),
    "fact_invoices": ("invoice_reconciliation", "invoice_id", "invoice_id"),
    "fact_payments": ("payments", "id", "payment_id"),
    "fact_claims": ("claim_reconciliation", "claim_id", "claim_id"),
    "fact_claim_payments": ("claim_payments", "id", "claim_payment_id"),
    "fact_commissions": ("commission_reconciliation", "commission_id", "commission_id"),
}
# Destino Gold → origen Silver independiente. Las sumas nunca cruzan conceptos.
AMOUNTS_05 = {
    "fact_invoices": {"amount_due": ("invoices", "amount_due")},
    "fact_payments": {"amount_paid": ("payments", "amount_paid")},
    "fact_claims": {
        "estimated_loss": ("claims", "estimated_loss"),
        "approved_amount": ("claim_assessments", "approved"),
        "deductible": ("claim_assessments", "deductible"),
    },
    "fact_claim_payments": {"paid_amount": ("claim_payments", "amount")},
    "fact_commissions": {"commission_amount": ("commissions", "amount")},
}

# Cada rol indica tanto el campo del calendario como el documento que lo origina.
# El orden de los roles se mantiene en la proyección de cada tabla.
DATE_ROLES = {
    "dim_policy": {"start_date_key": ("policies", "start_date"), "end_date_key": ("policies", "end_date")},
    "fact_invoices": {"issue_date_key": ("invoices", "issue_date"), "due_date_key": ("invoices", "due_date")},
    "fact_payments": {"payment_date_key": ("payments", "date")},
    "fact_claims": {"incident_date_key": ("claims", "incident_date"),
                    "report_date_key": ("claims", "report_date"),
                    "assessment_date_key": ("claim_assessments", "date")},
    "fact_claim_payments": {"settlement_date_key": ("claim_payments", "date")},
    "fact_commissions": {"commission_date_key": ("commissions", "date")},
}


def date_key(expression):
    return f"(year({expression}) * 10000 + month({expression}) * 100 + dayofmonth({expression}))"


def bounds_sql(silver):
    ranges = [
        f"SELECT min({col}) AS lo, max({col}) AS hi FROM {silver}.{table}"
        for roles in DATE_ROLES.values() for table, col in roles.values()
    ]
    return "SELECT min(lo) AS lo, max(hi) AS hi FROM (" + " UNION ALL ".join(ranges) + ") AS ranges"


def calendar_sql(first, last):
    # ISO de los extremos observados. El controlador verifica continuidad y unicidad.
    return f"""
        SELECT {date_key('d')} AS date_key, d AS calendar_date, year(d) AS calendar_year,
               quarter(d) AS quarter_number, month(d) AS month_number,
               year(d) * 100 + month(d) AS year_month, dayofmonth(d) AS day_of_month,
               pmod(dayofweek(d) + 5, 7) + 1 AS iso_weekday
        FROM (SELECT explode(sequence(DATE '{first}', DATE '{last}', INTERVAL 1 DAY)) AS d) days
    """


def gold_sql(silver, recon, first, last):
    return {
        "dim_date": calendar_sql(first, last),
        "dim_plan": f"""
            SELECT p.id AS plan_key, p.name AS plan_name, c.id AS category_id,
                   c.name AS category_name, p.max_coverage, p.min_premium
            FROM {silver}.policy_plans p
            JOIN {silver}.policy_categories c ON c.id = p.category_id
        """,
        "dim_policy": f"""
            SELECT id AS policy_key, plan_id AS plan_key, status AS policy_status,
                   {date_key("start_date")} AS start_date_key, {date_key("end_date")} AS end_date_key,
                   coverage, premium
            FROM {silver}.policies
        """,
        "fact_invoices": f"""
            SELECT i.invoice_id, i.policy_id AS policy_key, p.plan_id AS plan_key,
                   {date_key("i.issue_date")} AS issue_date_key, {date_key("i.due_date")} AS due_date_key,
                   i.invoice_status, i.collection_state, i.payment_count, i.amount_due
            FROM {recon}.invoice_reconciliation i
            JOIN {silver}.policies p ON p.id = i.policy_id
        """,
        "fact_payments": f"""
            SELECT r.id AS payment_id, r.invoice_id, i.policy_id AS policy_key, p.plan_id AS plan_key,
                   {date_key("r.date")} AS payment_date_key, r.method AS payment_method, r.amount_paid
            FROM {silver}.payments r
            JOIN {silver}.invoices i ON i.id = r.invoice_id
            JOIN {silver}.policies p ON p.id = i.policy_id
        """,
        "fact_claims": f"""
            SELECT c.claim_id, c.policy_id AS policy_key, p.plan_id AS plan_key, c.assessment_id,
                   {date_key("c.incident_date")} AS incident_date_key,
                   {date_key("c.report_date")} AS report_date_key,
                   {date_key("c.assessment_date")} AS assessment_date_key,
                   c.claim_status, c.assessment_status, c.settlement_state, c.payment_count,
                   c.estimated_loss, c.approved_amount, c.deductible
            FROM {recon}.claim_reconciliation c
            JOIN {silver}.policies p ON p.id = c.policy_id
        """,
        "fact_claim_payments": f"""
            SELECT r.id AS claim_payment_id, r.claim_id, c.policy_id AS policy_key, p.plan_id AS plan_key,
                   {date_key("r.date")} AS settlement_date_key, r.method AS settlement_method,
                   r.amount AS paid_amount
            FROM {silver}.claim_payments r
            JOIN {silver}.claims c ON c.id = r.claim_id
            JOIN {silver}.policies p ON p.id = c.policy_id
        """,
        "fact_commissions": f"""
            SELECT c.commission_id, c.policy_id AS policy_key, p.plan_id AS plan_key, c.payment_id,
                   c.invoice_id, {date_key("c.commission_date")} AS commission_date_key,
                   c.commission_status, c.rate, c.commission_amount, c.link_state,
                   c.amount_state, c.agent_check
            FROM {recon}.commission_reconciliation c
            JOIN {silver}.policies p ON p.id = c.policy_id
        """,
    }
