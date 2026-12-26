"""Preflight local opcional del subconjunto E01. Solo lee los CSV preparados y emite agregados."""
import csv
import hashlib
import json
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN
from pathlib import Path

from test_reconciliation import ROOT, OUTPUTS, cents, execute_query, in_memory


def require_metric(condition, label):
    if not condition:
        raise ValueError(label)


def load_selection(db):
    report = json.loads((ROOT / "reports/insurance_v2_100k.json").read_bytes())
    for table, spec in report["output_tables"].items():
        path = ROOT / "data/prepared/insurance_v2_100k_auto" / (table + ".csv")
        require_metric(hashlib.sha256(path.read_bytes()).hexdigest() == spec["sha256"], table)
        columns = [r[1] for r in db.execute(f"PRAGMA table_info({table})")]
        if not columns:
            continue
        with path.open(encoding="utf8", newline="") as fh:
            reader = csv.DictReader(fh, strict=True)
            require_metric(reader.fieldnames == list(spec["schema"]), table)
            placeholders = ",".join("?" for _ in columns)
            for row in reader:
                values = [cents(row[c]) if spec["schema"][c].startswith("DECIMAL") else row[c] for c in columns]
                db.execute(f"INSERT INTO {table} VALUES ({placeholders})", values)
        require_metric(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == spec["rows"], table)


def profile():
    db = in_memory()
    try:
        load_selection(db)
        result = {}
        for table, (key, parent, sql, money) in OUTPUTS.items():
            rows = execute_query(db, table)
            require_metric(set(rows) == {r[0] for r in db.execute(f"SELECT id FROM {parent}")}, key)
            item = {"rows": len(rows), "totals": {}, "states": {}, "flags": {}, "columns": list(next(iter(rows.values())))}
            result[table] = item
            for col, (origin, field) in money.items():
                raw = db.execute(f"SELECT sum({field}) FROM {origin}").fetchone()[0]
                require_metric(sum(r[col] for r in rows.values()) == raw, col)
                item["totals"][col] = str(Decimal(raw).scaleb(-2))
            for col in item["columns"]:
                if col.endswith(("_state", "_status", "_check")):
                    item["states"][col] = Counter(r[col] for r in rows.values())
                if col.endswith("_mismatch") or col.startswith(("invalid_", "payment_before_", "commission_before_", "outside_")):
                    item["flags"][col] = sum(bool(r[col]) for r in rows.values())
            if parent in ("invoices", "claims"):
                item["children"] = Counter(r["payment_count"] for r in rows.values())
                child = "payments" if parent == "invoices" else "claim_payments"
                n = db.execute(f"SELECT count(*) FROM {child}").fetchone()[0]
                require_metric(n == sum(r["payment_count"] for r in rows.values()), child)
            if parent == "invoices":
                item["unlinked_due"] = str(Decimal(sum(r["amount_due"] for r in rows.values()
                                                       if r["payment_count"] == 0)).scaleb(-2))
            if parent == "claims":
                approved = [r for r in rows.values() if r["claim_status"] == "approved"]
                item["approved_without_payment"] = sum(r["payment_count"] == 0 for r in approved)
                item["paid_as_approved"] = sum(r["payment_count"] > 0 and r["approval_difference"] == 0
                                              for r in approved)
                item["zero_without_payment"] = sum(r["payment_count"] == 0 and r["approved_amount"] == 0
                                                  for r in approved)
                item["zero_with_payment"] = sum(r["payment_count"] > 0 and r["paid_amount"] == 0
                                               for r in approved)
                require_metric((item["approved_without_payment"], item["paid_as_approved"]) == (155, 308),
                               "Base E03")
            if parent == "commissions":
                item["changed"] = item["ties"] = item["different_half_even"] = item["mismatch"] = 0
                item["shared"] = sum(r["commissions_on_payment"] > 1 for r in rows.values())
                for r in rows.values():
                    product = Decimal(r["payment_base"]) * Decimal(r["rate"]) / Decimal(10000)
                    expected = product.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                    require_metric(cents(str(expected)) == r["expected_amount"], "Comisión")
                    item["changed"] += expected != product
                    item["ties"] += abs(product - expected) == Decimal("0.005")
                    item["different_half_even"] += product.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN) != expected
                    item["mismatch"] += expected != Decimal(r["commission_amount"]).scaleb(-2)
        return result
    finally:
        db.close()


if __name__ == "__main__":
    print(json.dumps(profile(), indent=2))
