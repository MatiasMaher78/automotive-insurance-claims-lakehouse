"""Proyección local y validación de Insurance Sample Database v2, 100K."""
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "data/raw/insurance_v2_100k/csv.zip"
TARGET = ROOT / "data/prepared/insurance_v2_100k_auto"
REPORT = ROOT / "reports/insurance_v2_100k.json"
EXPECTED_HASH = "04171781e76a61ab68f82bd4867cf27c1fa59e8587cd577b6f14478431b18dc5"
URL = "https://database-sample-website.s3.eu-north-1.amazonaws.com/datasets/insurance-sample-database/v2/flagship/100k/csv.zip"

# Cada fila se selecciona por su padre ya filtrado. Las comisiones tienen dos padres.
COLUMNS = {
    "policy_categories": "id name",
    "policy_plans": "id category_id name max_coverage min_premium",
    "policies": "id plan_id coverage premium start_date end_date status",
    "vehicles": "id policy_id make model year value",
    "invoices": "id policy_id amount_due issue_date due_date status",
    "payments": "id invoice_id amount_paid date method",
    "commissions": "id policy_id payment_id amount date rate status",
    "claims": "id policy_id estimated_loss incident_date report_date status",
    "claim_assessments": "id claim_id approved date deductible status",
    "claim_payments": "id claim_id amount date method",
}
PARENTS = {"category_id": "policy_categories", "plan_id": "policy_plans",
           "policy_id": "policies", "invoice_id": "invoices",
           "payment_id": "payments", "claim_id": "claims"}
DOMAINS = {
    "policy_categories.name": {"Auto"},
    "policy_plans.name": {"Auto Basic", "Auto Standard", "Auto Plus", "Auto Premier", "Motorcycle"},
    "vehicles.make": set("Jeep Tesla Honda Subaru Kia Ford Nissan Mazda BMW Hyundai Toyota Chevrolet".split()),
    "vehicles.model": set("Sedan Coupe Pickup Minivan Hatchback SUV".split()),
    "policies.status": {"issued"},
    "invoices.status": {"issued"},
    "payments.method": {"bank transfer", "direct debit", "check", "card"},
    "commissions.status": {"paid", "pending"},
    "claims.status": {"approved", "denied", "under review"},
    "claim_assessments.status": {"approved", "denied", "pending"},
    "claim_payments.method": {"bank transfer", "check"},
}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def records(archive, table):
    with archive.open(table + ".csv") as member:
        with io.TextIOWrapper(member, encoding="utf-8-sig", newline="") as stream:
            yield from csv.DictReader(stream, strict=True)


def inspect_source(archive):
    names = archive.namelist()
    require(len(names) == len(set(names)) == 31 and archive.testzip() is None, "ZIP/CRC")
    tables = {}
    source_keys = {}
    for name in names:
        require(re.fullmatch(r"[a-z_]+\.csv", name), "Nombre de archivo")
        table = name[:-4]
        ids = set()
        with archive.open(name) as member:
            digest = hashlib.file_digest(member, "sha256").hexdigest()
        with io.TextIOWrapper(archive.open(name), encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            header = next(reader)
            require(header[0] == "id" and len(header) == len(set(header)), table)
            for row in reader:
                require(len(row) == len(header) and row[0].isdigit() and row[0] not in ids, table)
                ids.add(row[0])
        if table in COLUMNS:
            source_keys[table] = ids
        tables[table] = dict(rows=len(ids), columns=header, sha256=digest)
    require(sum(t["rows"] for t in tables.values()) == 255185, "Total de origen")
    require(tables["invoices"]["rows"] == 100000, "Tamaño de edición")
    for table, spec in COLUMNS.items():
        parents = [k for k in spec.split() if k in PARENTS]
        for row in records(archive, table):
            for k in parents:
                require(row[k] in source_keys[PARENTS[k]], f"FK de origen {table}.{k}")
    return tables


def select_auto(archive, folder):
    keys = {}
    for table, spec in COLUMNS.items():
        fields = spec.split()
        keys[table] = set()
        parents = [k for k in fields if k in PARENTS]
        with (folder / (table + ".csv")).open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fields, lineterminator="\n")
            writer.writeheader()
            for row in records(archive, table):
                if table == "policy_categories":
                    if row["name"] != "Auto":
                        continue
                else:
                    matches = [row[k] in keys[PARENTS[k]] for k in parents]
                    require(len(set(matches)) == 1, "Comisión con alcance incompatible")
                    if not all(matches):
                        continue
                writer.writerow({k: row[k] for k in fields})
                keys[table].add(row["id"])
    require(len(keys["policy_categories"]) == 1 and len(keys["policy_plans"]) == 5, "Planes Auto")
    return keys


def logical_type(table, column):
    if f"{table}.{column}" in DOMAINS:
        return "STRING"
    if column == "id" or column.endswith("_id"):
        return "BIGINT"
    if column in {"year", "rate"}:
        return "INT"
    if column == "date" or column.endswith("_date"):
        return "DATE"
    return "DECIMAL(18,2)"


def check_value(table, column, value, kind):
    label = f"{table}.{column}"
    if kind == "STRING":
        require(value in DOMAINS[label], label)
    elif kind == "DATE":
        require(date.fromisoformat(value).isoformat() == value, label)
    elif kind == "DECIMAL(18,2)":
        require(re.fullmatch(r"-?\d{1,16}(\.\d{1,2})?", value), label)
    else:
        limit = 2**63 if kind == "BIGINT" else 2**31
        require(value.isascii() and value.isdigit() and int(value) < limit, label)


def validate(folder, keys):
    data = {}
    results = {}
    for table, spec in COLUMNS.items():
        path = folder / (table + ".csv")
        schema = {k: logical_type(table, k) for k in spec.split()}
        rows = {}
        references = {}
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            require(reader.fieldnames == list(schema), table)
            for row in reader:
                require(None not in row and row["id"] not in rows, table)
                for k, kind in schema.items():
                    require(row[k] and row[k].strip(), f"Vacío en {table}.{k}")
                    check_value(table, k, row[k], kind)
                    if k in PARENTS:
                        parent = PARENTS[k]
                        require(row[k] in data[parent], f"FK {table}.{k}")
                        references[k] = parent + ".id"
                rows[row["id"]] = row
        require(rows.keys() == keys[table], table)
        data[table] = rows
        results[table] = dict(rows=len(rows), schema=schema, foreign_keys=references,
                              bytes=path.stat().st_size, sha256=sha(path))
    return data, results


def business_checks(data):
    policies, invoices, claims = (data[t] for t in ("policies", "invoices", "claims"))
    payments = data["payments"]
    vehicles = Counter(r["policy_id"] for r in data["vehicles"].values())
    assessed = {r["claim_id"]: r for r in data["claim_assessments"].values()}
    paid = {r["claim_id"] for r in data["claim_payments"].values()}
    errors = Counter()
    for row in data["commissions"].values():
        invoice = invoices[payments[row["payment_id"]]["invoice_id"]]
        errors["commission_policy_mismatch"] += invoice["policy_id"] != row["policy_id"]
    for row in payments.values():
        invoice = invoices[row["invoice_id"]]
        errors["payment_amount_mismatch"] += Decimal(row["amount_paid"]) != Decimal(invoice["amount_due"])
    for row in claims.values():
        policy = policies[row["policy_id"]]
        errors["outside_term"] += not policy["start_date"] <= row["incident_date"] <= policy["end_date"]
        errors["reported_before_incident"] += row["report_date"] < row["incident_date"]
    for row in data["claim_payments"].values():
        claim = row["claim_id"]
        errors["unapproved_payout"] += claims[claim]["status"] != "approved"
        assessment = assessed[claim]
        # El importe aprobado ya incorpora la franquicia en esta versión.
        errors["approved_payout_mismatch"] += Decimal(row["amount"]) != Decimal(assessment["approved"])
    require(len(assessed) == len(data["claim_assessments"]) == len(claims), "Evaluaciones")
    require(len(paid) == len(data["claim_payments"]), "Pagos repetidos por siniestro")
    require(not errors.total(), str(errors))
    return dict(rule_exceptions=errors, policies_without_vehicle=len(policies.keys() - vehicles.keys()),
                policies_with_multiple_vehicles=sum(n > 1 for n in vehicles.values()),
                claims_by_status=Counter(r["status"] for r in claims.values()),
                approved_without_payment=sum(r["status"] == "approved" and k not in paid
                                             for k, r in claims.items()),
                invoices_without_payment=len(invoices.keys() - {r["invoice_id"] for r in payments.values()}))


def main():
    require(sha(SOURCE) == EXPECTED_HASH, "Cambió el ZIP v2 100K")
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(exist_ok=True)
    package = TARGET.with_suffix(".zip")
    with TemporaryDirectory(dir=TARGET.parent) as temp:
        folder = Path(temp) / TARGET.name
        folder.mkdir()
        with zipfile.ZipFile(SOURCE) as archive:
            source = inspect_source(archive)
            keys = select_auto(archive, folder)
        data, output = validate(folder, keys)
        checks = business_checks(data)
        bundle = Path(temp) / package.name
        with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(folder.glob("*.csv")):
                info = zipfile.ZipInfo(path.name)
                archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(bundle) as archive:
            require(archive.testzip() is None and len(archive.namelist()) == len(output), "Paquete")
            for table, stats in output.items():
                require(hashlib.sha256(archive.read(table + ".csv")).hexdigest() == stats["sha256"], table)
        report = dict(url=URL, version="v2", size="100K", license="CC0 1.0",
                      source_sha256=sha(SOURCE), source_bytes=SOURCE.stat().st_size,
                      source_tables=source, source_rows=sum(t["rows"] for t in source.values()),
                      output_tables=output, output_rows=sum(map(len, data.values())),
                      zip_crc_errors=0, duplicate_primary_keys=0, empty_fields=0,
                      foreign_keys_checked=sum(len(t["foreign_keys"]) for t in output.values()),
                      orphan_references=0, checks=checks, package_sha256=sha(bundle))
        if TARGET.exists():
            require(sorted(p.name for p in TARGET.iterdir()) == sorted(p.name for p in folder.iterdir())
                    and all(sha(TARGET / p.name) == sha(p) for p in folder.iterdir()),
                    "La carpeta existente difiere")
        else:
            folder.rename(TARGET)
        bundle.replace(package)
        REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print({k: len(v) for k, v in data.items()}, report["output_rows"], checks)


if __name__ == "__main__":
    main()
