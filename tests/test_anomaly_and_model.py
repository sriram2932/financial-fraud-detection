import json
import tempfile
import unittest
from pathlib import Path

from financial_fraud_detection.anomaly import find_anomalies, robust_zscores
from financial_fraud_detection.beneish import assess_all
from financial_fraud_detection.model import Company, load_companies

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "sample_companies.json"


class TestRobustZscores(unittest.TestCase):
    def test_outlier_gets_large_z(self):
        z = robust_zscores([1.0, 1.02, 0.98, 1.01, 0.99, 1.0, 2.5])
        self.assertGreater(z[-1], 5)
        self.assertLess(abs(z[0]), 2.5)

    def test_no_spread_gives_zeros(self):
        self.assertEqual(robust_zscores([1.0, 1.0, 1.0, 1.0]), [0.0] * 4)

    def test_too_few_values_gives_zeros(self):
        self.assertEqual(robust_zscores([1.0, 9.0]), [0.0, 0.0])

    def test_floor_stops_absurd_z(self):
        values = [1.0, 1.0, 1.0, 1.0, 1.0, 1.45]
        unfloored = robust_zscores(values)
        floored = robust_zscores(values, min_mad=0.10)
        self.assertLess(abs(floored[-1]), abs(unfloored[-1]) if unfloored[-1] else 99)
        self.assertLess(floored[-1], 10)


class TestSampleData(unittest.TestCase):
    def setUp(self):
        self.companies = load_companies(SAMPLE)
        self.assessments = assess_all(self.companies)

    def test_twelve_companies(self):
        self.assertEqual(len(self.companies), 12)

    def test_verdict_counts(self):
        counts = {"flagged": 0, "watch": 0, "clear": 0}
        for a in self.assessments:
            counts[a.verdict] += 1
        self.assertEqual(counts, {"flagged": 4, "watch": 2, "clear": 6})

    def test_riskiest_is_clementi(self):
        top = self.assessments[0]
        self.assertEqual(top.name, "Clementi Consumer Electronics")
        self.assertAlmostEqual(top.score, -0.59, places=2)

    def test_ranking_is_riskiest_first(self):
        scores = [a.score for a in self.assessments]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_flagged_companies_have_peer_anomalies(self):
        anomalies = find_anomalies(self.assessments)
        for a in self.assessments:
            if a.verdict == "flagged":
                self.assertTrue(anomalies[a.name], a.name)
            if a.verdict == "clear":
                self.assertFalse(anomalies[a.name], a.name)

    def test_clear_companies_score_below_watch_line(self):
        for a in self.assessments:
            if a.verdict == "clear":
                self.assertLess(a.score, -2.22)


class TestLoading(unittest.TestCase):
    def _write(self, name, text):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_csv_round_trip(self):
        companies = load_companies(SAMPLE)
        fields = [
            "sales", "receivables", "cogs", "current_assets", "ppe",
            "securities", "total_assets", "depreciation", "sga",
            "current_liabilities", "long_term_debt", "net_income",
            "cash_flow_ops",
        ]
        header = ["name", "sector"] + [f"prior_{f}" for f in fields] \
            + [f"current_{f}" for f in fields]
        rows = [",".join(header)]
        for c in companies[:2]:
            row = [c.name, c.sector] \
                + [str(getattr(c.prior, f)) for f in fields] \
                + [str(getattr(c.current, f)) for f in fields]
            rows.append(",".join(row))
        loaded = load_companies(self._write("in.csv", "\n".join(rows) + "\n"))
        self.assertEqual([c.name for c in loaded], [c.name for c in companies[:2]])
        self.assertEqual(loaded[0].current.sales, companies[0].current.sales)

    def test_securities_defaults_to_zero(self):
        raw = json.loads(SAMPLE.read_text(encoding="utf-8"))["companies"][0]
        del raw["prior"]["securities"]
        del raw["current"]["securities"]
        company = Company.from_dict(raw)
        self.assertEqual(company.current.securities, 0.0)

    def test_missing_figure_is_named(self):
        raw = json.loads(SAMPLE.read_text(encoding="utf-8"))["companies"][0]
        del raw["current"]["sales"]
        with self.assertRaisesRegex(ValueError, "missing figure 'sales'"):
            Company.from_dict(raw)

    def test_cogs_above_sales_rejected(self):
        raw = json.loads(SAMPLE.read_text(encoding="utf-8"))["companies"][0]
        raw["current"]["cogs"] = raw["current"]["sales"] + 1
        with self.assertRaisesRegex(ValueError, "cost of goods sold"):
            Company.from_dict(raw)

    def test_assets_must_add_up(self):
        raw = json.loads(SAMPLE.read_text(encoding="utf-8"))["companies"][0]
        raw["current"]["current_assets"] = raw["current"]["total_assets"]
        with self.assertRaisesRegex(ValueError, "more than total assets"):
            Company.from_dict(raw)

    def test_duplicate_names_rejected(self):
        raw = json.loads(SAMPLE.read_text(encoding="utf-8"))
        raw["companies"][1]["name"] = raw["companies"][0]["name"]
        path = self._write("dup.json", json.dumps(raw))
        with self.assertRaisesRegex(ValueError, "unique"):
            load_companies(path)

    def test_missing_file(self):
        with self.assertRaisesRegex(ValueError, "file not found"):
            load_companies(ROOT / "data" / "nope.json")


if __name__ == "__main__":
    unittest.main()
