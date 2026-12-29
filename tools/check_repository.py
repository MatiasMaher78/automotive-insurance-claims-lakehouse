"""Inspección local de archivos para CI. Solo lee contenido candidato a Git."""
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BRONZE_REPORT = "reports/bronze_validation_02.md"
PRIVATE_FOLDERS = {
    "data", "datasets", "reports", "artifacts", "evidence", "evidencias", "logs",
    "output", "exports", "snapshots", "credentials", "secrets", ".databricks",
    ".aws", ".azure", ".ssh", ".venv", "venv", "env", "node_modules",
}
PUBLIC_EXTENSIONS = {".py", ".md", ".sql"}
CONFIGS = {"LICENSE", ".gitignore", "pytest.ini", "requirements-test.txt", ".github/workflows/ci.yml"}
MAX_BYTES = 512 * 1024

# Indicar la regla y la línea. El contenido que disparó la alerta permanece local.
SIGNATURES = {
    "token": r"\b(?:dapi[a-z0-9]{24,}|gh[pousr]_[a-z0-9_]{20,}|github_pat_\w{24,}|"
             r"(?:AKIA|ASIA)[A-Z0-9]{16}|eyJ[\w-]{12,}\.[\w-]{12,}\.[\w-]+)\b",
    "clave privada": r"-----BEGIN (?:[A-Z0-9 ]* )?PRIVATE KEY-----",
    "credencial": r"""\b(?:password|passwd|secret|client_secret|token|access_token|api_key|"""
                  r"""databricks_token|aws_secret_access_key)['"]?\s*[:=]\s*['"]?[^\s'"\x60$<>{},;]{5,}""",
    "autorización": r"(?i)\b(?:bearer|basic)\s+[a-z0-9+_./=-]{14,}|https?://[^\s/]+:[^\s/]+@",
    "correo o directorio personal": r"(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|"
                                    r"(?:/Users/|/home/|[a-z]:[\\/]+Users[\\/]+)[a-z0-9_.-]+",
    "workspace privado": r"(?i)https?://(?!(?:docs|www)\.databricks\.com(?:[/:?#]|$))[a-z0-9.-]+\.(?:databricks\.com|azuredatabricks\.net)"
                         r"""|\b(?:job_id|run_id|workspace_id|cluster_id|warehouse_id|org_id)['"]?\s*[:=]\s*['"]?[\w-]{5,}""",
    "evidencia cruda": r"(?i)^\s*\w+\s+(?:SKIPPED|VALIDATED|CREATED)\s+\d+\s+version\s+\d+\s+CREATE TABLE",
}


def allowed_path(name):
    path = PurePosixPath(name)
    if name == BRONZE_REPORT:
        return True
    if set(name.lower().split("/")) & PRIVATE_FOLDERS:
        return False
    if any(part.startswith((".env", ".databrickscfg", "credentials", "secrets.")) for part in name.lower().split("/")):
        return False
    if name in CONFIGS:
        return True
    if path.suffix == ".json" and path.parent == PurePosixPath("jobs"):
        return path.stem in {"automotive_insurance_lakehouse", "automotive_insurance_recovery_lab"}
    return path.suffix in PUBLIC_EXTENSIONS and not name.startswith(".github/")


def findings(body):
    for rule, pattern in SIGNATURES.items():
        match = re.search(pattern, body, re.MULTILINE | re.IGNORECASE)
        if match:
            yield rule, body.count("\n", 0, match.start()) + 1


def candidates():
    raw = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT
    )
    return sorted(set(raw.decode("utf-8").split("\0")) - {""})


def check_tree():
    errors = 0
    names = candidates()
    if not names:
        raise ValueError("Inventario vacío")
    for index, name in enumerate(names, 1):
        path = ROOT / name
        if not allowed_path(name) or path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
            print(f"Archivo {index}: ruta, tipo o tamaño fuera de la lista pública")
            errors += 1
            continue
        try:
            body = path.read_text(encoding="utf-8-sig")
        except UnicodeError:
            print(f"Archivo {index}: se requiere texto UTF-8")
            errors += 1
            continue
        if "\x00" in body:
            print(f"Archivo {index}: contenido binario")
            errors += 1
        if path.suffix == ".py" and path.parent != ROOT / "notebooks":
            try:
                compile(body, name, "exec")
            except SyntaxError as error:
                print(f"Archivo {index}, línea {error.lineno}: sintaxis Python inválida")
                errors += 1
        for rule, line in findings(body):
            print(f"Archivo {index}, línea {line}: {rule}")
            errors += 1
    print(f"Archivos revisados: {len(names)}. Alertas: {errors}")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(check_tree())
