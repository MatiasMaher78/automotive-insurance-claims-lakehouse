"""Ejercicio local de las proyecciones y KPI de E05. Solo SQLite en memoria y enteros de escala dos."""
import csv
import hashlib
import json
import re
import sqlite3
from datetime import date, timedelta
from decimal import Decimal

# Reutilizar el adaptador de las consultas de E04 y la conversión decimal exacta.
from test_reconciliation import NB, ROOT, OUTPUTS, cents, execute_query, in_memory


def read_notebook(name):
    return (NB / name).read_text(encoding="utf-8-sig")


def load_model():
    ns = {}
    exec(compile(read_notebook("09_gold_model.py"), "09_gold_model.py", "exec"), ns)
    return ns


MODEL = load_model()
KPI = [re.sub(r"(?m)^--.*$", "", sql).strip() for sql in
       read_notebook("12_gold_analytics.sql").split("-- COMMAND ----------")]
KPI = [sql for sql in KPI if sql]


def local_session():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    for schema in ("silver", "reconciliation", "gold"):
        db.execute(f"ATTACH ':memory:' AS {schema}")
    db.create_function("year", 1, lambda val: date.fromisoformat(val).year)
    db.create_function("month", 1, lambda val: date.fromisoformat(val).month)
    db.create_function("quarter", 1, lambda val: (date.fromisoformat(val).month - 1) // 3 + 1)
    db.create_function("dayofmonth", 1, lambda val: date.fromisoformat(val).day)
    db.create_function("dayofweek", 1, lambda val: date.fromisoformat(val).isoweekday() % 7 + 1)
    db.create_function("pmod", 2, lambda value, divisor: value % divisor)
    return db


def project(db):
    first, last = db.execute(MODEL["bounds_sql"]("silver")).fetchone()
    start, end = date.fromisoformat(first), date.fromisoformat(last)
    if not 0 <= (end - start).days < 5000:
        raise ValueError("Rango local inesperado")
    db.execute("CREATE TEMP TABLE active_days(d TEXT)")
    db.executemany("INSERT INTO active_days VALUES (?)",
                   [((start + timedelta(days=n)).isoformat(),) for n in range((end - start).days + 1)])
    queries = MODEL["gold_sql"]("silver", "reconciliation", first, last)
    for table, sql in queries.items():
        if table == "dim_date":
            # Solo sustituir explode(sequence(...)). La proyección de claves y atributos es la real.
            sql, hits = re.subn(r"FROM \(SELECT explode\(sequence\(.*?\)\) AS d\) days", "FROM active_days", sql)
            if hits != 1:
                raise ValueError("Revisar adaptador del calendario")
        db.execute(f"CREATE TABLE gold.{table} AS {sql}")
    return first, last


def analytical_results(db):
    # La única adaptación de los siete SELECT es retirar el catálogo de Unity Catalog.
    return [[dict(r) for r in db.execute(sql.replace("automotive_insurance.gold.", "gold."))] for sql in KPI]


def scalar(db, query):
    return db.execute(query).fetchone()[0]


def verify_keys(db):
    def fail_if(query, reason):
        if db.execute(query).fetchone() is not None:
            raise ValueError(reason)

    for table, (origin, raw, pk) in MODEL["GRAINS"].items():
        layer = "reconciliation" if origin in MODEL["RECON_PARENTS"] else "silver"
        fail_if(f"SELECT {pk} FROM gold.{table} GROUP BY {pk} HAVING {pk} IS NULL OR count(*) <> 1",
                f"PK: {table}")
        for lhs, rhs in [(f"SELECT {pk} FROM gold.{table}", f"SELECT {raw} FROM {layer}.{origin}"),
                         (f"SELECT {raw} FROM {layer}.{origin}", f"SELECT {pk} FROM gold.{table}")]:
            fail_if(f"{lhs} EXCEPT {rhs}", f"Grano: {table}")
        if table.startswith("fact_"):
            fail_if(f"SELECT policy_key, plan_key FROM gold.{table} EXCEPT "
                    "SELECT policy_key, plan_key FROM gold.dim_policy", f"Póliza/plan: {table}")
    fail_if("SELECT plan_key FROM gold.dim_policy EXCEPT SELECT plan_key FROM gold.dim_plan", "Plan inválido")
    for t, roles in MODEL["DATE_ROLES"].items():
        for k, (source, raw) in roles.items():
            pk = MODEL["GRAINS"][t][2]
            foreign = "claim_id" if source == "claim_assessments" else "id"
            fail_if(f"SELECT {pk},{k} FROM gold.{t} EXCEPT SELECT {foreign},"
                    f"{MODEL['date_key'](raw)} FROM silver.{source}", f"Rol: {t}.{k}")
            fail_if(f"SELECT {k} FROM gold.{t} EXCEPT SELECT date_key FROM gold.dim_date", f"Fecha: {t}.{k}")
    days = db.execute("SELECT date_key, calendar_date FROM gold.dim_date ORDER BY calendar_date").fetchall()
    if not days or len({row[0] for row in days}) != len(days):
        raise ValueError("Calendario duplicado o vacío")
    first = date.fromisoformat(days[0][1])
    for i, (key, raw) in enumerate(days):
        day = first + timedelta(days=i)
        if day.isoformat() != raw or int(day.strftime("%Y%m%d")) != key:
            raise ValueError("Calendario discontinuo")


def verify_money(db):
    totals = {}
    for table, fields in MODEL["AMOUNTS_05"].items():
        pk = MODEL["GRAINS"][table][2]
        for field, (source, col) in fields.items():
            parent = "claim_id" if source == "claim_assessments" else "id"
            original = sorted(db.execute(f"SELECT {parent},{col} FROM silver.{source}").fetchall(),
                              key=lambda r: r[0])
            projected = db.execute(f"SELECT {pk},{field} FROM gold.{table} ORDER BY {pk}").fetchall()
            if [tuple(r) for r in original] != [tuple(r) for r in projected]:
                raise ValueError(f"Diferencia por clave {table}.{field}")
            total = sum(r[1] for r in projected)
            if total != scalar(db, f"SELECT sum({col}) FROM silver.{source}"):
                raise ValueError(f"Diferencia total {field}")
            totals[field] = str(Decimal(total).scaleb(-2))
    return totals


def load_local(db):
    manifest = json.loads((ROOT / "reports/insurance_v2_100k.json").read_bytes())
    # E04 usa proyecciones más estrechas de los mismos CSV verificados.
    base = in_memory()
    try:
        for table, spec in manifest["output_tables"].items():
            path = ROOT / "data/prepared/insurance_v2_100k_auto" / (table + ".csv")
            if hashlib.sha256(path.read_bytes()).hexdigest() != spec["sha256"]:
                raise ValueError(table)
            with path.open(encoding="utf8", newline="") as fh:
                reader = csv.DictReader(fh, strict=True)
                if reader.fieldnames != list(spec["schema"]):
                    raise ValueError("Cabecera: " + table)
                fields = list(spec["schema"])
                db.execute(f"CREATE TABLE silver.{table} (" + ",".join(fields) + ")")
                shape = [r[1] for r in base.execute(f"PRAGMA table_info({table})")]
                for row in reader:
                    typed = {}
                    for col, typ in spec["schema"].items():
                        if typ in ("INT", "BIGINT"):
                            typed[col] = int(row[col])
                        elif typ.startswith("DECIMAL"):
                            typed[col] = cents(row[col])
                        else:
                            typed[col] = row[col]
                    db.execute(f"INSERT INTO silver.{table} VALUES (" + ",".join("?" for _ in fields) + ")",
                               tuple(typed.values()))
                    if shape:
                        base.execute(f"INSERT INTO {table} VALUES (" + ",".join("?" for _ in shape) + ")",
                                     tuple(typed[k] for k in shape))
            if scalar(db, f"SELECT count(*) FROM silver.{table}") != spec["rows"]:
                raise ValueError("Filas " + table)
        reconcile(db, base)
    finally:
        base.close()


def reconcile(db, base):
    for table in OUTPUTS:
        values = list(execute_query(base, table).values())
        cols = list(values[0])
        db.execute(f"CREATE TABLE reconciliation.{table} (" + ",".join(cols) + ")")
        db.executemany(f"INSERT INTO reconciliation.{table} VALUES (" + ",".join("?" for _ in cols) + ")",
                       [tuple(row.values()) for row in values])


def verify_results(db, queries):
    def require(condition, label):
        if not condition:
            raise ValueError(label)

    def total(rows, key):
        return sum(row[key] for row in rows)

    portfolio, invoices, months, claims, settlements, fees, plans = queries
    require(portfolio == [{"policy_count": 2667}], "Cartera")
    require(tuple(invoices[0].values()) == (33078, 30408, 2670, 421210990, 91.9282), "Emisión")
    require(len(months) == 42 and len(plans) == 5, "Meses y planes")
    require(tuple(months[0].values()) == (202301, 76, 1025640, 27, 384170), "Primer mes")
    require([total(claims, k) for k in list(claims[0])[1:]] == [650, 463, 113, 74, 155], "Siniestros")
    require(total(settlements, "zero_amount_movements") == 121, "Liquidaciones en cero")
    for status, count, amount in [("paid", 2457, 3125028), ("pending", 210, 269983)]:
        subset = [row for row in fees if row["commission_status"] == status]
        require((total(subset, "commissions"), total(subset, "commission_total")) == (count, amount), status)
    expected = {"policy_count": 2667, "issued_invoices": 33078, "full_invoices": 30408,
                "without_receipt": 2670, "issued_amount": 421210990, "receipt_count": 30408,
                "received_amount": 387164485, "reported_claims": 650, "approved_claims": 463,
                "settlements": 308, "settled_amount": 33912798, "commissions": 2667, "commission_total": 3395011}
    for metric, value in expected.items():
        require(total(plans, metric) == value, metric)
    for block, fields in [(months, ("invoices", "billed_amount", "receipts", "received_amount")),
                          (settlements, ("settlements", "settled_amount"))]:
        require([total(block, k) for k in fields] == ([33078, 421210990, 30408, 387164485]
                if block is months else [308, 33912798]), "Control mensual")
    require(scalar(db, "SELECT count(*) FROM gold.fact_commissions WHERE agent_check='NOT_EVALUABLE'") == 2667,
            "Identidad de agente")


def profile_gold():
    db = local_session()
    try:
        load_local(db)
        bounds = project(db)
        verify_keys(db)
        totals = verify_money(db)
        observed = {name: scalar(db, f"SELECT count(*) FROM gold.{name}") for name in MODEL["ROWS_05"]}
        if observed != MODEL["ROWS_05"]:
            raise ValueError(observed)
        queries = analytical_results(db)
        verify_results(db, queries)
        return dict(bounds=bounds, rows=observed, totals=totals, queries=queries)
    finally:
        db.close()


if __name__ == "__main__":
    evidence = profile_gold()
    tables = evidence.pop("queries")
    print(evidence)
    for n, table in enumerate(tables, 1):
        print("Consulta", n, len(table), "filas")
        for row in table:
            print(" | ".join(str(v) for v in row.values()))
