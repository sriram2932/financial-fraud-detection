import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from financial_fraud_detection import report
from financial_fraud_detection.anomaly import find_anomalies
from financial_fraud_detection.beneish import assess_all
from financial_fraud_detection.cli import main
from financial_fraud_detection.model import load_companies

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "sample_companies.json"


def run_cli(*args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(list(args))
    return code, out.getvalue(), err.getvalue()


class TestCli(unittest.TestCase):
    def test_rank_text(self):
        code, out, _ = run_cli("rank")
        self.assertEqual(code, 0)
        self.assertIn("4 flagged, 2 watch, 6 clear", out)
        self.assertIn("Clementi Consumer Electronics", out)

    def test_rank_fail_on_flag_exits_1(self):
        code, _, _ = run_cli("rank", "--fail-on-flag")
        self.assertEqual(code, 1)

    def test_rank_json_parses(self):
        code, out, _ = run_cli("rank", "--format", "json")
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["counts"], {"flagged": 4, "watch": 2, "clear": 6})
        self.assertEqual(len(payload["companies"]), 12)
        self.assertIn("DSRI", payload["companies"][0]["indices"])

    def test_rank_csv_has_header_and_rows(self):
        code, out, _ = run_cli("rank", "--format", "csv")
        self.assertEqual(code, 0)
        lines = out.strip().splitlines()
        self.assertEqual(len(lines), 13)
        self.assertTrue(lines[0].startswith("rank,company,sector,m_score"))

    def test_score_by_partial_name(self):
        code, out, _ = run_cli("score", "clementi")
        self.assertEqual(code, 0)
        self.assertIn("M-Score -0.59", out)
        self.assertIn("DSRI added", out)

    def test_score_unknown_name_exits_2(self):
        code, _, err = run_cli("score", "no such company")
        self.assertEqual(code, 2)
        self.assertIn("No company matching", err)

    def test_explain_covers_all_indices(self):
        code, out, _ = run_cli("explain")
        self.assertEqual(code, 0)
        for name in ("DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA"):
            self.assertIn(name, out)

    def test_validate_sample(self):
        code, out, _ = run_cli("validate")
        self.assertEqual(code, 0)
        self.assertIn("12 companies", out)

    def test_bad_file_exits_2(self):
        code, _, err = run_cli("rank", str(ROOT / "data" / "missing.json"))
        self.assertEqual(code, 2)
        self.assertIn("Error:", err)


class TestReports(unittest.TestCase):
    def setUp(self):
        self.assessments = assess_all(load_companies(SAMPLE))
        self.anomalies = find_anomalies(self.assessments)

    def test_markdown_ranking_table(self):
        text = report.ranking_markdown(self.assessments, self.anomalies)
        self.assertIn("| Rank | Company |", text)
        self.assertIn("FLAGGED", text)

    def test_detail_markdown_explains_indices(self):
        top = self.assessments[0]
        text = report.detail_markdown(top, self.anomalies[top.name], 11)
        self.assertIn("Days sales in receivables index", text)
        self.assertIn("not as a finding of fraud", text)

    def test_no_long_dashes_anywhere(self):
        texts = [
            report.ranking_text(self.assessments, self.anomalies),
            report.ranking_markdown(self.assessments, self.anomalies),
            report.explain_text(),
            (ROOT / "README.md").read_text(encoding="utf-8"),
        ]
        for text in texts:
            for dash in [chr(c) for c in (0x2014, 0x2013, 0x2015, 0x2212)]:
                self.assertNotIn(dash, text)


if __name__ == "__main__":
    unittest.main()
