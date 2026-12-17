"""Peer anomaly check: who looks odd next to the rest of the sample?

The M-Score uses fixed 1990s coefficients. This second pass asks a simpler
question: within the companies you loaded, whose indices sit far from the
pack? It uses a robust z-score built on the median and the median absolute
deviation, so one wild company does not drag the average around and hide
itself.

With a small sample this is a prompt to look, not proof of anything. The
report says how many peers each company was compared against.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass

from .beneish import COEFFICIENTS, Assessment

ANOMALY_Z = 2.5

# Smallest spread treated as real, per measure. Without a floor, a sample
# where half the companies share nearly the same index value gives a tiny
# MAD and absurd z-scores like 14 for a modest gap. A 0.10 floor on ratio
# indices says a 10 percent index move is the smallest spread worth scaling by.
MIN_MAD = {"TATA": 0.005, "M-Score": 0.10}
DEFAULT_MIN_MAD = 0.10


def robust_zscores(values: list[float], min_mad: float = 0.0) -> list[float]:
    """Median and MAD based z-scores, with an optional spread floor."""
    if len(values) < 3:
        return [0.0] * len(values)
    median = statistics.median(values)
    mad = statistics.median([abs(v - median) for v in values])
    mad = max(mad, min_mad)
    if mad == 0:
        return [0.0] * len(values)
    return [0.6745 * (v - median) / mad for v in values]


@dataclass(frozen=True)
class Anomaly:
    company: str
    measure: str
    value: float
    zscore: float


def find_anomalies(assessments: list[Assessment]) -> dict[str, list[Anomaly]]:
    """Anomalies by company name, strongest first within each company."""
    measures = list(COEFFICIENTS) + ["M-Score"]
    by_company: dict[str, list[Anomaly]] = {a.name: [] for a in assessments}
    for measure in measures:
        if measure == "M-Score":
            values = [a.score for a in assessments]
        else:
            values = [getattr(a.indices, measure) for a in assessments]
        floor = MIN_MAD.get(measure, DEFAULT_MIN_MAD)
        for assessment, value, z in zip(
            assessments, values, robust_zscores(values, min_mad=floor)
        ):
            if abs(z) >= ANOMALY_Z:
                by_company[assessment.name].append(
                    Anomaly(assessment.name, measure, value, z)
                )
    for anomalies in by_company.values():
        anomalies.sort(key=lambda a: abs(a.zscore), reverse=True)
    return by_company
