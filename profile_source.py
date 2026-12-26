"""Perfil agregado de la entrega de Kaggle v1. Solo biblioteca estándar."""
import csv
import hashlib
import json
import sqlite3
import zipfile
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data/raw"
ZIP = RAW / "synthetic-auto-insurance-claims.zip"
DB = RAW / "auto_insurance_claims.sqlite"
SQL = RAW / "checks.sql"
EXPECTED = {"policyholders": 30000, "vehicles": 37000, "policies": 37000,
            "claims": 50000, "claim_payments": 38843}
DATES = {"date_of_birth", "licensed_since", "start_date", "end_date",
         "loss_date", "reported_on", "paid_on"}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_files():
    if digest(ZIP) != "85ba80a7025a530013cfa0f5ebeac4b8d9beabfb2692c1db92aa2ac5da17b910":
        raise ValueError("Cambió el ZIP local de referencia")
    if digest(SQL) != "b81bcfe3f42a95f0cdffb9fe9fd96599657dedc7d3604e24da165ab2f35286b4":
        raise ValueError("Cambió el SQL revisado")
    names = {DB.name} | {table + ".csv" for table in EXPECTED}
    with zipfile.ZipFile(ZIP) as archive:
        if sorted(archive.namelist()) != sorted(names) or archive.testzip():
            raise ValueError("Contenido o CRC del ZIP")
        for name in names:
            with archive.open(name) as member:
                if hashlib.file_digest(member, "sha256").hexdigest() != digest(RAW / name):
                    raise ValueError(name)
    return {f.name: {"bytes": f.stat().st_size, "sha256": digest(f)}
            for f in [ZIP, SQL, DB, *sorted(RAW.glob("*.csv"))]}


def parse(value, kind):
    if kind == "DATE":
        return date.fromisoformat(value).isoformat()
    if kind == "INTEGER":
        result = int(value)
        if not -(2**31) <= result < 2**31:
            raise ValueError("Fuera de INTEGER")
        return result
    if kind.startswith("NUMERIC"):
        number = Decimal(str(value))
        precision = int(kind[8:].split(",")[0])
        if not number.is_finite() or abs(number) >= 10**(precision - 2) or number != number.quantize(Decimal(".01")):
            raise ValueError("Importe inválido")
        return number
    if not isinstance(value, str):
        raise ValueError("Se esperaba texto")
    return value


def profile(db, table):
    schema = db.execute(f"PRAGMA table_info({table})").fetchall()
    types = {name: "DATE" if name in DATES else kind for _, name, kind, *_ in schema}
    pk, = [row[1] for row in schema if row[5]]
    if not all(name.isidentifier() for name in types):
        raise ValueError(table)
    nulls = dict.fromkeys(types, 0)
    blanks = nulls.copy()
    repeated = 0
    seen = set()
    rows = db.execute(f"SELECT * FROM {table} ORDER BY {pk}")
    with (RAW / f"{table}.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader) != list(types):
            raise ValueError(f"Cabecera de {table}")
        count = 0
        for count, (record, row) in enumerate(zip(reader, rows, strict=True), 1):
            for name, value, actual in zip(types, record, row, strict=True):
                nulls[name] += actual is None
                blanks[name] += not value.strip()
                if actual is None or not value.strip() or parse(value, types[name]) != parse(actual, types[name]):
                    raise ValueError(f"{table}.{name}, fila {count}")
            if row in seen:
                repeated += 1
            seen.add(row)
    distinct = db.execute(f"SELECT COUNT(DISTINCT {pk}) FROM {table}").fetchone()[0]
    if count != EXPECTED[table] or repeated or count != distinct:
        raise ValueError(f"Conteo o duplicados en {table}")
    return {"rows": count, "primary_key": pk, "duplicate_keys": count - distinct,
            "duplicate_rows": repeated, "expected_types": types,
            "sqlite_nulls": nulls, "csv_blanks": blanks, "csv_sqlite_rows_matched": count}


def main():
    files = verify_files()
    db = sqlite3.connect(DB.as_uri() + "?mode=ro&immutable=1", uri=True)
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA query_only=ON")
    db.execute("PRAGMA temp_store=MEMORY")
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("Integridad SQLite")
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Referencia huérfana")
    tables = {name: profile(db, name) for name in EXPECTED}
    lines = SQL.read_text(encoding="utf-8").splitlines()
    statements = "\n".join(line for line in lines if not line.lstrip().startswith("--"))
    queries = [q.strip() for q in statements.split(";") if q.strip()]
    if len(queries) != 35:
        raise ValueError("Cantidad de controles del proveedor")
    # El control 29 busca pagos por siniestro. Indexar solo una copia privada.
    memory = sqlite3.connect(":memory:")
    db.backup(memory)
    db.close()
    memory.execute("CREATE INDEX payment_claim ON claim_payments(claim_id)")
    memory.execute("PRAGMA query_only=ON")
    checks = {}
    for index, query in enumerate(queries, 1):
        result = memory.execute(query).fetchall()
        if result != [(0,)]:
            raise ValueError(f"Control {index}: {result}")
        checks[str(index)] = result[0][0]
    memory.close()
    report = {"provider_expected_rows": EXPECTED, "files": files, "zip_crc_errors": 0,
              "sqlite_integrity": "ok", "foreign_key_errors": 0, "tables": tables,
              "total_rows": sum(t["rows"] for t in tables.values()),
              "provider_check_results": checks}
    output = ROOT / "reports/source_profile.json"
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(report["total_rows"], "filas,", len(checks), "controles OK")


if __name__ == "__main__":
    main()
