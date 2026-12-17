"""Demo: rank the sample companies, then open up the riskiest one.

Run from the repo root: python3 scripts/demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from financial_fraud_detection import report  # noqa: E402
from financial_fraud_detection.anomaly import find_anomalies  # noqa: E402
from financial_fraud_detection.beneish import assess_all  # noqa: E402
from financial_fraud_detection.model import load_companies  # noqa: E402


def main() -> int:
    data = Path(__file__).resolve().parent.parent / "data" / "sample_companies.json"
    assessments = assess_all(load_companies(data))
    anomalies = find_anomalies(assessments)
    print(report.ranking_text(assessments, anomalies))
    riskiest = assessments[0]
    print("Opening up the riskiest company in the sample:\n")
    print(report.detail_text(
        riskiest, anomalies.get(riskiest.name, []), len(assessments) - 1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
