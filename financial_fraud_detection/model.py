"""Company accounts: the input data and how it is loaded.

Each company needs two years of figures, prior and current, because every
Beneish index compares this year with last year. Amounts can be in any
currency and any unit (dollars, thousands, millions) as long as one company
uses the same unit for both years. The indices are ratios, so the unit
cancels out.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

FIELDS = (
    "sales",
    "receivables",
    "cogs",
    "current_assets",
    "ppe",
    "securities",
    "total_assets",
    "depreciation",
    "sga",
    "current_liabilities",
    "long_term_debt",
    "net_income",
    "cash_flow_ops",
)

# Fields that may be left out of the input. Securities defaults to zero
# because plenty of small companies hold none.
OPTIONAL_FIELDS = {"securities"}


@dataclass(frozen=True)
class YearFigures:
    sales: float
    receivables: float
    cogs: float
    current_assets: float
    ppe: float
    securities: float
    total_assets: float
    depreciation: float
    sga: float
    current_liabilities: float
    long_term_debt: float
    net_income: float
    cash_flow_ops: float

    @classmethod
    def from_dict(cls, raw: dict, where: str) -> "YearFigures":
        values = {}
        for field in FIELDS:
            if field not in raw or raw[field] in ("", None):
                if field in OPTIONAL_FIELDS:
                    values[field] = 0.0
                    continue
                raise ValueError(f"{where}: missing figure '{field}'")
            try:
                values[field] = float(raw[field])
            except (TypeError, ValueError):
                raise ValueError(
                    f"{where}: figure '{field}' is not a number: {raw[field]!r}"
                ) from None
        figures = cls(**values)
        figures.validate(where)
        return figures

    def validate(self, where: str) -> None:
        if self.sales <= 0:
            raise ValueError(f"{where}: sales must be above zero")
        if self.total_assets <= 0:
            raise ValueError(f"{where}: total assets must be above zero")
        if self.cogs < 0 or self.cogs >= self.sales:
            raise ValueError(
                f"{where}: cost of goods sold must be at least zero and "
                "below sales, otherwise the gross margin index is meaningless"
            )
        for field in (
            "receivables",
            "current_assets",
            "ppe",
            "securities",
            "depreciation",
            "sga",
            "current_liabilities",
            "long_term_debt",
        ):
            if getattr(self, field) < 0:
                raise ValueError(f"{where}: {field} cannot be negative")
        if self.ppe + self.depreciation <= 0:
            raise ValueError(
                f"{where}: property, plant and equipment plus depreciation "
                "must be above zero"
            )
        hard_assets = self.current_assets + self.ppe + self.securities
        if hard_assets > self.total_assets * 1.001:
            raise ValueError(
                f"{where}: current assets plus PPE plus securities "
                f"({hard_assets:,.2f}) is more than total assets "
                f"({self.total_assets:,.2f})"
            )

    @property
    def gross_margin(self) -> float:
        return (self.sales - self.cogs) / self.sales

    @property
    def leverage(self) -> float:
        return (self.current_liabilities + self.long_term_debt) / self.total_assets


@dataclass(frozen=True)
class Company:
    name: str
    sector: str
    prior: YearFigures
    current: YearFigures

    @classmethod
    def from_dict(cls, raw: dict) -> "Company":
        name = str(raw.get("name", "")).strip()
        if not name:
            raise ValueError("a company is missing its name")
        for year in ("prior", "current"):
            if year not in raw:
                raise ValueError(f"{name}: missing '{year}' year figures")
        return cls(
            name=name,
            sector=str(raw.get("sector", "")).strip(),
            prior=YearFigures.from_dict(raw["prior"], f"{name} prior year"),
            current=YearFigures.from_dict(raw["current"], f"{name} current year"),
        )


def load_companies(path: str | Path) -> list[Company]:
    """Load companies from a JSON or CSV file.

    JSON shape: a list of companies, or an object with a "companies" list.
    Each company has name, sector, prior and current, where prior and
    current hold the figures listed in FIELDS.

    CSV shape: one row per company, with name and sector columns and one
    column per figure prefixed prior_ or current_, for example prior_sales
    and current_sales.
    """
    path = Path(path)
    if not path.exists():
        raise ValueError(f"file not found: {path}")
    suffix = path.suffix.lower()
    if suffix == ".json":
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}: not valid JSON ({exc})") from None
        if isinstance(raw, dict):
            raw = raw.get("companies")
        if not isinstance(raw, list) or not raw:
            raise ValueError(f"{path}: expected a non-empty list of companies")
        companies = [Company.from_dict(item) for item in raw]
    elif suffix == ".csv":
        companies = _load_csv(path)
    else:
        raise ValueError(f"{path}: use a .json or .csv file")
    names = [c.name.lower() for c in companies]
    if len(set(names)) != len(names):
        raise ValueError(f"{path}: company names must be unique")
    return companies


def _load_csv(path: Path) -> list[Company]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError(f"{path}: no company rows found")
    companies = []
    for row in rows:
        raw = {
            "name": row.get("name", ""),
            "sector": row.get("sector", ""),
            "prior": {f: row.get(f"prior_{f}") for f in FIELDS},
            "current": {f: row.get(f"current_{f}") for f in FIELDS},
        }
        # Drop empty optional cells so the default can apply.
        for year in ("prior", "current"):
            raw[year] = {
                k: v for k, v in raw[year].items() if v not in ("", None)
            }
        companies.append(Company.from_dict(raw))
    return companies
