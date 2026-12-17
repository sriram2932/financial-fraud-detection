"""Reports: ranking table, one company in detail, CSV and JSON."""

from __future__ import annotations

import csv
import io
import json

from .anomaly import Anomaly
from .beneish import (
    FLAG_THRESHOLD,
    INDEX_INFO,
    WATCH_THRESHOLD,
    Assessment,
)

VERDICT_LABEL = {
    "flagged": "FLAGGED",
    "watch": "watch",
    "clear": "clear",
}


def _counts(assessments: list[Assessment]) -> dict[str, int]:
    counts = {"flagged": 0, "watch": 0, "clear": 0}
    for a in assessments:
        counts[a.verdict] += 1
    return counts


def ranking_text(assessments: list[Assessment],
                 anomalies: dict[str, list[Anomaly]]) -> str:
    counts = _counts(assessments)
    lines = [
        "Financial fraud screen: Beneish M-Score ranking",
        f"{len(assessments)} companies. Flagged above {FLAG_THRESHOLD}, "
        f"watch above {WATCH_THRESHOLD}, clear below that.",
        f"Result: {counts['flagged']} flagged, {counts['watch']} watch, "
        f"{counts['clear']} clear.",
        "",
        f"{'#':>3}  {'Company':<36} {'M-Score':>8} {'Prob.':>7}  "
        f"{'Verdict':<8} {'Peer flags':>10}  Top driver",
    ]
    for rank, a in enumerate(assessments, start=1):
        driver = a.drivers[0][0] if a.drivers else "-"
        lines.append(
            f"{rank:>3}  {a.name:<36} {a.score:>8.2f} {a.probability:>6.1%}  "
            f"{VERDICT_LABEL[a.verdict]:<8} {len(anomalies.get(a.name, [])):>10}  {driver}"
        )
    lines += [
        "",
        "A flag means look closer. It does not prove fraud. Fast growing",
        "honest companies can score high, and the sample data is made up.",
    ]
    return "\n".join(lines) + "\n"


def ranking_markdown(assessments: list[Assessment],
                     anomalies: dict[str, list[Anomaly]]) -> str:
    counts = _counts(assessments)
    lines = [
        "# Financial fraud screen: Beneish M-Score ranking",
        "",
        f"{len(assessments)} companies. Flagged above {FLAG_THRESHOLD}, "
        f"watch above {WATCH_THRESHOLD}, clear below that. "
        f"Result: {counts['flagged']} flagged, {counts['watch']} watch, "
        f"{counts['clear']} clear.",
        "",
        "| Rank | Company | Sector | M-Score | Probability | Verdict | Peer flags | Top driver |",
        "| ---: | --- | --- | ---: | ---: | --- | ---: | --- |",
    ]
    for rank, a in enumerate(assessments, start=1):
        driver = a.drivers[0][0] if a.drivers else "-"
        lines.append(
            f"| {rank} | {a.name} | {a.company.sector} | {a.score:.2f} | "
            f"{a.probability:.1%} | {VERDICT_LABEL[a.verdict]} | "
            f"{len(anomalies.get(a.name, []))} | {driver} |"
        )
    lines += [
        "",
        "A flag means look closer. It does not prove fraud. Fast growing "
        "honest companies can score high, and the sample data is made up.",
        "",
    ]
    return "\n".join(lines)


def detail_text(a: Assessment, anomalies: list[Anomaly], peers: int) -> str:
    lines = [
        f"{a.name}" + (f" ({a.company.sector})" if a.company.sector else ""),
        f"M-Score {a.score:.2f}, probability {a.probability:.1%}, "
        f"verdict {VERDICT_LABEL[a.verdict]} "
        f"(flagged above {FLAG_THRESHOLD}, watch above {WATCH_THRESHOLD})",
        "",
        "The eight indices:",
    ]
    for name, (title, _text) in INDEX_INFO.items():
        value = getattr(a.indices, name)
        lines.append(f"  {name:<5} {value:>7.3f}  {title}")
    lines.append("")
    if a.drivers:
        lines.append("What pushed the score up most, against a neutral company:")
        for name, value in a.drivers:
            lines.append(f"  {name} added {value:+.2f}")
        lines.append("")
    if a.flags:
        lines.append("Indices past their rule of thumb level:")
        lines += [f"  - {flag}" for flag in a.flags]
        lines.append("")
    if anomalies:
        lines.append(f"Odd next to its {peers} peers (robust z-score):")
        for anomaly in anomalies:
            lines.append(
                f"  - {anomaly.measure} {anomaly.value:.3f}, z {anomaly.zscore:+.1f}"
            )
        lines.append("")
    lines.append(
        "Read this as a prompt to check the accounts, not as a finding of fraud."
    )
    return "\n".join(lines) + "\n"


def detail_markdown(a: Assessment, anomalies: list[Anomaly], peers: int) -> str:
    lines = [
        f"# {a.name}",
        "",
        f"Sector: {a.company.sector or 'not stated'}. "
        f"M-Score **{a.score:.2f}**, probability {a.probability:.1%}, "
        f"verdict **{VERDICT_LABEL[a.verdict]}** "
        f"(flagged above {FLAG_THRESHOLD}, watch above {WATCH_THRESHOLD}).",
        "",
        "| Index | Value | What it asks |",
        "| --- | ---: | --- |",
    ]
    for name, (title, text) in INDEX_INFO.items():
        lines.append(f"| {name} | {getattr(a.indices, name):.3f} | {title}. {text} |")
    lines.append("")
    if a.drivers:
        lines.append("What pushed the score up most, against a neutral company:")
        lines.append("")
        lines += [f"- {name} added {value:+.2f}" for name, value in a.drivers]
        lines.append("")
    if a.flags:
        lines.append("Indices past their rule of thumb level:")
        lines.append("")
        lines += [f"- {flag}" for flag in a.flags]
        lines.append("")
    if anomalies:
        lines.append(f"Odd next to its {peers} peers (robust z-score):")
        lines.append("")
        lines += [
            f"- {an.measure} {an.value:.3f}, z {an.zscore:+.1f}" for an in anomalies
        ]
        lines.append("")
    lines.append(
        "Read this as a prompt to check the accounts, not as a finding of fraud."
    )
    lines.append("")
    return "\n".join(lines)


def ranking_csv(assessments: list[Assessment],
                anomalies: dict[str, list[Anomaly]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["rank", "company", "sector", "m_score", "probability", "verdict",
         "peer_flags", "top_driver",
         "DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA"]
    )
    for rank, a in enumerate(assessments, start=1):
        writer.writerow(
            [rank, a.name, a.company.sector, f"{a.score:.4f}",
             f"{a.probability:.4f}", a.verdict,
             len(anomalies.get(a.name, [])),
             a.drivers[0][0] if a.drivers else ""]
            + [f"{getattr(a.indices, name):.4f}" for name in INDEX_INFO]
        )
    return buffer.getvalue()


def ranking_json(assessments: list[Assessment],
                 anomalies: dict[str, list[Anomaly]]) -> str:
    payload = {
        "thresholds": {"flagged_above": FLAG_THRESHOLD, "watch_above": WATCH_THRESHOLD},
        "counts": _counts(assessments),
        "companies": [
            {
                "rank": rank,
                "name": a.name,
                "sector": a.company.sector,
                "m_score": round(a.score, 4),
                "probability": round(a.probability, 4),
                "verdict": a.verdict,
                "indices": {k: round(v, 4) for k, v in a.indices.as_dict().items()},
                "drivers": [
                    {"index": name, "contribution": round(value, 4)}
                    for name, value in a.drivers
                ],
                "flags": list(a.flags),
                "peer_anomalies": [
                    {"measure": an.measure, "value": round(an.value, 4),
                     "zscore": round(an.zscore, 2)}
                    for an in anomalies.get(a.name, [])
                ],
            }
            for rank, a in enumerate(assessments, start=1)
        ],
    }
    return json.dumps(payload, indent=2) + "\n"


def explain_text() -> str:
    lines = [
        "The eight Beneish indices, in plain words",
        "",
        "M = -4.84 + 0.920 DSRI + 0.528 GMI + 0.404 AQI + 0.892 SGI",
        "    + 0.115 DEPI - 0.172 SGAI - 0.327 LVGI + 4.679 TATA",
        "",
        f"Above {FLAG_THRESHOLD}: flagged. Between {WATCH_THRESHOLD} and "
        f"{FLAG_THRESHOLD}: watch. Below {WATCH_THRESHOLD}: clear.",
        "A company with no change on last year and profit backed by cash",
        "scores -2.48.",
        "",
    ]
    for name, (title, text) in INDEX_INFO.items():
        lines.append(f"{name}: {title}")
        lines.append(f"  {text}")
        lines.append("")
    lines.append(
        "The score is a screen, not a verdict. It was fitted on 1990s "
        "manipulators, it rewards growth with suspicion, and it cannot see "
        "anything the two years of figures do not show."
    )
    return "\n".join(lines) + "\n"
