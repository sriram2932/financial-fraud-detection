"""The Beneish M-Score: eight indices, one score, plain words.

Messod Beneish built the model in the 1990s from companies that had been
caught manipulating their earnings. It compares this year with last year
across eight ratios. A company booking sales it has not collected, letting
profit run ahead of cash, or stretching depreciation leaves fingerprints in
those ratios.

The score is a screening flag, not a verdict. A high score says "look
closer", never "this company committed fraud". Fast growing honest
companies score high too, which the README is upfront about.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .model import Company

# Published Beneish coefficients, eight variable model.
INTERCEPT = -4.84
COEFFICIENTS = {
    "DSRI": 0.920,
    "GMI": 0.528,
    "AQI": 0.404,
    "SGI": 0.892,
    "DEPI": 0.115,
    "SGAI": -0.172,
    "LVGI": -0.327,
    "TATA": 4.679,
}

# Common cut-offs. Above -1.78 the model flags likely manipulation.
# Between -2.22 and -1.78 is a grey zone worth watching. Below -2.22 the
# accounts look unremarkable on this measure. Sources vary slightly on the
# grey zone edge, so both numbers are stated rather than hidden.
FLAG_THRESHOLD = -1.78
WATCH_THRESHOLD = -2.22

INDEX_INFO = {
    "DSRI": (
        "Days sales in receivables index",
        "Are receivables growing faster than sales? Above 1 means customers "
        "owe more of each sales dollar than last year. Booked sales that "
        "never turn into cash show up here first.",
    ),
    "GMI": (
        "Gross margin index",
        "Last year's gross margin divided by this year's. Above 1 means the "
        "margin got worse. A deteriorating margin is pressure: it gives "
        "management a reason to dress the numbers up.",
    ),
    "AQI": (
        "Asset quality index",
        "The share of assets that are neither current assets, plant nor "
        "securities, compared with last year. Above 1 means more of the "
        "balance sheet is soft stuff like capitalised costs, which is where "
        "expenses get parked to flatter profit.",
    ),
    "SGI": (
        "Sales growth index",
        "This year's sales divided by last year's. Growth itself is not "
        "wrongdoing, but fast growers face pressure to keep growing, and "
        "the model treats that pressure as a risk factor.",
    ),
    "DEPI": (
        "Depreciation index",
        "Last year's depreciation rate divided by this year's. Above 1 "
        "means assets are being depreciated more slowly, which lifts profit "
        "without any cash changing hands.",
    ),
    "SGAI": (
        "Selling, general and admin index",
        "Admin and selling costs as a share of sales, compared with last "
        "year. A sharp fall while sales jump can mean costs are being "
        "deferred or capitalised instead of expensed.",
    ),
    "LVGI": (
        "Leverage index",
        "Debt as a share of assets, compared with last year. Rising "
        "leverage means tighter loan covenants and more pressure to report "
        "good numbers. In the model it carries a small negative weight, so "
        "it is context more than a driver.",
    ),
    "TATA": (
        "Total accruals to total assets",
        "Profit minus operating cash flow, scaled by assets. Near zero is "
        "healthy: profit backed by cash. A large positive number means "
        "profit is running well ahead of the cash coming in, the single "
        "strongest warning in the model.",
    ),
}

# Rule of thumb levels for calling an index out in words. These are for
# reading the report, not part of the published model.
FLAG_LEVELS = {
    "DSRI": ("above", 1.10),
    "GMI": ("above", 1.10),
    "AQI": ("above", 1.10),
    "SGI": ("above", 1.20),
    "DEPI": ("above", 1.10),
    "SGAI": ("below", 0.90),
    "LVGI": ("above", 1.10),
    "TATA": ("above", 0.03),
}


@dataclass(frozen=True)
class Indices:
    DSRI: float
    GMI: float
    AQI: float
    SGI: float
    DEPI: float
    SGAI: float
    LVGI: float
    TATA: float

    def as_dict(self) -> dict[str, float]:
        return {name: getattr(self, name) for name in COEFFICIENTS}


def compute_indices(company: Company) -> Indices:
    p, c = company.prior, company.current
    dsri = (c.receivables / c.sales) / (p.receivables / p.sales) if p.receivables else 1.0
    gmi = p.gross_margin / c.gross_margin
    soft_prior = 1 - (p.current_assets + p.ppe + p.securities) / p.total_assets
    soft_current = 1 - (c.current_assets + c.ppe + c.securities) / c.total_assets
    aqi = soft_current / soft_prior if soft_prior > 0 else 1.0
    sgi = c.sales / p.sales
    dep_rate_prior = p.depreciation / (p.ppe + p.depreciation)
    dep_rate_current = c.depreciation / (c.ppe + c.depreciation)
    depi = dep_rate_prior / dep_rate_current if dep_rate_current > 0 else 1.0
    sgai = (c.sga / c.sales) / (p.sga / p.sales) if p.sga else 1.0
    lvgi = c.leverage / p.leverage if p.leverage > 0 else 1.0
    tata = (c.net_income - c.cash_flow_ops) / c.total_assets
    return Indices(
        DSRI=dsri, GMI=gmi, AQI=aqi, SGI=sgi,
        DEPI=depi, SGAI=sgai, LVGI=lvgi, TATA=tata,
    )


def m_score(indices: Indices) -> float:
    total = INTERCEPT
    for name, coefficient in COEFFICIENTS.items():
        total += coefficient * getattr(indices, name)
    return total


def manipulation_probability(score: float) -> float:
    """Phi(score): the model read as a normal cumulative probability."""
    return 0.5 * (1 + math.erf(score / math.sqrt(2)))


def verdict(score: float) -> str:
    if score > FLAG_THRESHOLD:
        return "flagged"
    if score > WATCH_THRESHOLD:
        return "watch"
    return "clear"


def contributions(indices: Indices) -> dict[str, float]:
    """How much each index moved the score away from a neutral company.

    Neutral means every ratio index at 1.0 (no change on last year) and
    accruals at zero. A neutral company scores -2.48. Positive values here
    pushed the score up towards the flag line.
    """
    result = {}
    for name, coefficient in COEFFICIENTS.items():
        neutral = 0.0 if name == "TATA" else 1.0
        result[name] = coefficient * (getattr(indices, name) - neutral)
    return result


def index_flags(indices: Indices) -> list[str]:
    """Plain word callouts for indices past their rule of thumb level."""
    flags = []
    for name, (direction, level) in FLAG_LEVELS.items():
        value = getattr(indices, name)
        crossed = value > level if direction == "above" else value < level
        if crossed:
            title = INDEX_INFO[name][0]
            flags.append(f"{name} {value:.2f}: {title.lower()} is {direction} {level:.2f}")
    return flags


@dataclass(frozen=True)
class Assessment:
    company: Company
    indices: Indices
    score: float
    probability: float
    verdict: str
    flags: tuple[str, ...]
    drivers: tuple[tuple[str, float], ...]  # top upward contributions

    @property
    def name(self) -> str:
        return self.company.name


def assess(company: Company) -> Assessment:
    indices = compute_indices(company)
    score = m_score(indices)
    ranked = sorted(contributions(indices).items(), key=lambda kv: kv[1], reverse=True)
    drivers = tuple((name, value) for name, value in ranked if value > 0.02)[:3]
    return Assessment(
        company=company,
        indices=indices,
        score=score,
        probability=manipulation_probability(score),
        verdict=verdict(score),
        flags=tuple(index_flags(indices)),
        drivers=drivers,
    )


def assess_all(companies: list[Company]) -> list[Assessment]:
    """Assess every company, riskiest first."""
    return sorted((assess(c) for c in companies), key=lambda a: a.score, reverse=True)
