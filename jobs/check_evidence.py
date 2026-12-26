"""Cotejo offline de cinco salidas de texto. No contacta al workspace ni ejecuta notebooks."""
import argparse
import ast
from collections import Counter
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
JOBS = ROOT / "jobs"
MAIN = JOBS / "automotive_insurance_lakehouse.json"


def literal(notebook, key):
    # Leer solo literales de los contratos aprobados. Los módulos requieren Spark.
    source = (ROOT / "notebooks" / notebook).read_text(encoding="utf-8-sig")
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id == key:
            return ast.literal_eval(node.value)
    raise ValueError(f"Contrato ausente: {key}")


def baseline():
    sources = literal("00_bronze_contract.py", "FILES")
    bronze = {name: spec["rows"] for name, spec in sources.items()}
    financial = literal("09_gold_controls.py", "SOURCE_ROWS_05")
    gold = literal("09_gold_model.py", "ROWS_05")
    counts = [bronze, bronze, financial, gold]
    approved = {}
    for number, layer in enumerate(("bronze", "silver", "financial", "gold"), 2):
        folder = "reports" if number == 2 else "docs"
        label = "validation" if number == 2 else "review"
        report = (ROOT / folder / f"{layer}_{label}_{number:02}.md").read_text(encoding="utf-8-sig")
        prefix = "" if number == 2 else f"E0{number}_FINGERPRINT = "
        matches = re.findall(rf"^{prefix}([0-9a-f]{{64}})$", report, re.MULTILINE)
        if len(matches) != 1:
            raise ValueError(f"Referencia ambigua o incompleta en E0{number}")
        approved[f"E0{number}"] = matches[0]
    return counts, approved


def inventory_sql():
    """Generar una consulta de solo lectura para copiar en un editor SQL autorizado."""
    counts, _ = baseline()
    measures = []
    for schema, tables in zip(("bronze", "silver", "reconciliation", "gold"), counts, strict=True):
        for table, rows in tables.items():
            if not re.fullmatch("[a-z][a-z0-9_]*", table) or type(rows) is not int or rows < 1:
                raise ValueError("Contrato de inventario inválido")
            measures.append(f"SELECT '{schema}' AS layer, '{table}' AS destination, {rows} AS expected_rows, "
                            f"count(*) AS observed_rows FROM automotive_insurance.{schema}.{table}")
    return """WITH inventory AS (
""" + "\nUNION ALL\n".join(measures) + """
)
SELECT i.layer, i.destination, i.expected_rows, i.observed_rows,
       t.table_type, t.data_source_format,
       CASE WHEN i.expected_rows = i.observed_rows
                 AND t.table_type = 'MANAGED' AND upper(t.data_source_format) = 'DELTA'
            THEN 'OK' ELSE 'REVIEW' END AS inventory_check
FROM inventory i
LEFT JOIN automotive_insurance.information_schema.tables t
  ON i.layer = t.table_schema AND i.destination = t.table_name
ORDER BY i.layer, i.destination
""" + ";"


def verify_output(lines, sizes, approved, index):
    """Una salida por intento exitoso, sin mezclar runs ni unir varias reparaciones."""
    phase = f"E0{min(index + 2, 5)}"
    validation = index == 4
    passes = 1 if validation else 2
    action = "VALIDATED" if validation else "SKIPPED"
    expected = Counter(f"{t} {action} {n} version 0 CREATE TABLE AS SELECT" for t, n in sizes.items())
    summary = f"CREATED 0 SKIPPED {0 if validation else len(sizes)}"
    if index >= 2:
        summary += f" VALIDATED {len(sizes) if validation else 0}"
    end = ("IDEMPOTENCY_OK", "SILVER_IDEMPOTENCY_OK", "E04_IDEMPOTENCY_OK",
           "E05_IDEMPOTENCY_OK", "E05_VALIDATION_OK")[index]
    closing = f"{end} {len(sizes)} {action}"
    if not validation:
        closing += " | 0 cambios de versión"

    pending = Counter()
    fingerprints = []
    completed = 0
    origins = set()
    silver_errors = 0
    for line in lines:
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "CREATED":
            if line != summary or pending != expected or fingerprints != [approved[phase]]:
                raise ValueError(f"{phase} pasada {completed + 1}: revisar acciones, tablas, historial y huella")
            completed += 1
            pending.clear()
            fingerprints.clear()
        elif re.fullmatch(r"E0[2-5]_FINGERPRINT", parts[0]):
            key = parts[0][:3]
            if parts != [parts[0], approved[key]]:
                raise ValueError(f"{key}: huella diferente")
            origins.add(key)
            if key == phase:
                fingerprints.append(parts[1])
        elif parts[0] == "SOURCE_OK":
            source = {"silver": ("E03", "10", "73434"), "reconciliation": ("E04", "3", "36395")}
            if len(parts) != 5 or parts[1].split(".")[-1] not in source:
                raise ValueError("Origen Gold inesperado")
            key, tables, rows = source[parts[1].split(".")[-1]]
            if parts[2:] != [tables, rows, approved[key]]:
                raise ValueError(f"{key}: inventario o huella de entrada Gold diferente")
            origins.add(key)
        elif len(parts) > 1 and parts[1] in ("CREATED", "SKIPPED", "VALIDATED"):
            pending[line] += 1
        elif parts[0] == "ERROR" and index == 1:
            silver_errors += 1
            if len(parts) == 3 and parts[-1] == "0":
                continue
            raise ValueError(f"{phase}: error de calidad")
    if index == 1 and not silver_errors:
        raise ValueError("Faltan controles críticos Silver")
    required = (set(), {"E02"}, {"E03"}, {"E03", "E04"}, {"E03", "E04"})[index]
    if not required.issubset(origins):
        raise ValueError("Falta evidencia de las fuentes")
    if completed != passes or pending or fingerprints or lines.count(closing) != 1:
        raise ValueError(f"{phase}: número de pasadas, detalle o cierre incompleto")


def audit(directory):
    counts, approved = baseline()
    tasks = json.loads(MAIN.read_text(encoding="utf-8"))["tasks"]
    for index, task in enumerate(tasks):
        key = task["task_key"]
        path = directory / (key + ".txt")
        lines = [" ".join(line.split()) for line in path.read_text(encoding="utf-8-sig").splitlines()]
        try:
            verify_output(lines, counts[min(index, 3)], approved, index)
        except ValueError as exc:
            raise ValueError(f"{key}: {exc}") from exc
        print("OUTPUT_MATCH", key)
    print("Inventario único", sum(map(len, counts)), "tablas", sum(sum(c.values()) for c in counts), "filas")
    print("Cotejo de texto local. Corroborar historial de Lakeflow, intentos, tiempos y calidad en el workspace.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--inventory-sql", action="store_true", help="Mostrar SQL de lectura sin ejecutarlo")
    action.add_argument("directory", nargs="?", type=Path, help="Carpeta local con una salida depurada por tarea")
    try:
        args = parser.parse_args()
        if args.inventory_sql:
            print(inventory_sql())
        else:
            audit(args.directory)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Evidencia incompleta o distinta. {error}\n")
