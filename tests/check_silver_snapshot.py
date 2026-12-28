"""E03 · Cotejo de los diez archivos preparados. Ejecutar solo con el corte local completo."""
import csv
import hashlib
import json
import unittest

from test_silver import ROOT, SilverFixture


class PreparedSilver(SilverFixture):
    def test_prepared_contract_integration(self):
        summary = ROOT / "reports/insurance_v2_100k.json"
        self.assertTrue(summary.is_file(), "Este control requiere el manifiesto local de E01")
        self.assertEqual(hashlib.sha256(summary.read_bytes()).hexdigest(), self.env["REPORT_SHA256"])
        expected = json.loads(summary.read_bytes())["output_tables"]
        for t, spec in expected.items():
            self.assertEqual(spec["schema"], self.env["SCHEMAS"][t])
            self.assertEqual(spec["foreign_keys"], self.env["REFERENCES"][t])
            path = ROOT / "data/prepared/insurance_v2_100k_auto" / (t + ".csv")
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), self.env["FILES"][t]["sha256"])
            with path.open(encoding="utf8", newline="") as stream:
                reader = csv.reader(stream, strict=True)
                self.assertEqual(next(reader), list(spec["schema"]))
                rows = list(reader)
                self.assertEqual(len(rows), spec["rows"])
                self.assertEqual(self.env["rows_digest"](rows), self.env["ROW_DIGESTS"][t])
                for row in rows:
                    for raw, (column, kind) in zip(row, spec["schema"].items(), strict=True):
                        if self.invalid(raw, kind, t, column):
                            self.fail(f"Formato incompatible en {t}.{column}")


if __name__ == "__main__":
    unittest.main()
