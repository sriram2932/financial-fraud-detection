"""Build data/sample_companies.json: 12 made up companies, two years each.

Amounts are in SGD thousands. Six companies are meant to look ordinary,
two sit in the grey zone, and four carry the classic manipulation pattern:
sales jump, receivables jump faster, profit runs ahead of cash, depreciation
slows down, and soft assets pile up. The names are invented. Any resemblance
to a real company is coincidence, and the README says so.

Run from the repo root: python3 scripts/make_sample_data.py
"""

import json
from pathlib import Path

# name, sector, prior sales, sales growth, receivables share of sales
# (prior, current), gross margin (prior, current), prior total assets,
# asset mix (current assets, PPE, securities) as shares of total assets
# (prior, current), depreciation rate (prior, current), SGA share of sales
# (prior, current), leverage (prior, current), net margin, cash flow as a
# multiple of net income.
PROFILES = [
    ("Harbourline Foods", "Food manufacturing", 800, 0.05, (0.14, 0.145),
     (0.32, 0.315), 900, ((0.42, 0.38, 0.02), (0.415, 0.385, 0.02)),
     (0.09, 0.09), (0.16, 0.158), (0.45, 0.45), 0.055, 1.15),
    ("Tanjong Retail Group", "Retail", 1200, 0.07, (0.08, 0.082),
     (0.28, 0.285), 1100, ((0.48, 0.30, 0.01), (0.485, 0.295, 0.01)),
     (0.11, 0.11), (0.14, 0.14), (0.50, 0.49), 0.045, 1.20),
    ("Meridian Components", "Electronics components", 650, 0.04, (0.18, 0.175),
     (0.35, 0.345), 750, ((0.40, 0.42, 0.03), (0.405, 0.415, 0.03)),
     (0.10, 0.10), (0.15, 0.152), (0.42, 0.42), 0.07, 1.10),
    ("Kallang Logistics", "Logistics", 950, 0.09, (0.16, 0.165),
     (0.24, 0.24), 1400, ((0.35, 0.50, 0.01), (0.345, 0.505, 0.01)),
     (0.08, 0.082), (0.12, 0.12), (0.55, 0.54), 0.04, 1.25),
    ("Orchid Pharma Supplies", "Pharmaceutical supplies", 520, 0.12, (0.15, 0.16),
     (0.42, 0.425), 600, ((0.45, 0.28, 0.04), (0.455, 0.275, 0.04)),
     (0.09, 0.09), (0.20, 0.195), (0.38, 0.39), 0.09, 1.05),
    ("Bukit Timah Furniture", "Furniture", 430, 0.02, (0.13, 0.14),
     (0.38, 0.36), 500, ((0.46, 0.32, 0.01), (0.465, 0.315, 0.01)),
     (0.10, 0.10), (0.18, 0.185), (0.44, 0.46), 0.035, 0.95),
    ("Northgate Software", "Software", 700, 0.22, (0.12, 0.15),
     (0.68, 0.70), 650, ((0.55, 0.12, 0.08), (0.54, 0.12, 0.08)),
     (0.16, 0.15), (0.30, 0.27), (0.30, 0.32), 0.11, 0.85),
    ("Pioneer Packaging", "Packaging", 580, 0.16, (0.15, 0.19),
     (0.30, 0.32), 700, ((0.42, 0.40, 0.02), (0.40, 0.38, 0.02)),
     (0.10, 0.085), (0.15, 0.14), (0.48, 0.53), 0.065, 0.55),
    ("Serangoon Textiles", "Textiles", 760, 0.18, (0.14, 0.20),
     (0.29, 0.33), 850, ((0.43, 0.39, 0.02), (0.39, 0.36, 0.02)),
     (0.10, 0.08), (0.16, 0.145), (0.47, 0.55), 0.075, 0.35),
    ("Apex Marine Services", "Marine services", 900, 0.34, (0.15, 0.27),
     (0.26, 0.34), 1200, ((0.38, 0.46, 0.01), (0.34, 0.40, 0.01)),
     (0.09, 0.055), (0.14, 0.11), (0.52, 0.63), 0.10, 0.10),
    ("Clementi Consumer Electronics", "Consumer electronics retail", 1500, 0.42,
     (0.10, 0.21), (0.22, 0.31), 1600,
     ((0.52, 0.24, 0.02), (0.46, 0.20, 0.02)),
     (0.13, 0.07), (0.11, 0.085), (0.58, 0.70), 0.085, 0.05),
    ("Jurong Industrial Holdings", "Industrial holdings", 1100, 0.28, (0.17, 0.29),
     (0.31, 0.40), 1500, ((0.40, 0.44, 0.02), (0.35, 0.38, 0.02)),
     (0.09, 0.05), (0.15, 0.115), (0.50, 0.62), 0.095, 0.15),
]


def year(sales, rec_share, margin, total_assets, mix, dep_rate, sga_share,
         leverage, net_income, cash_flow):
    ca, ppe, sec = (round(total_assets * share, 2) for share in mix)
    # Depreciation charge that gives the wanted rate: dep / (PPE + dep).
    depreciation = ppe * dep_rate / (1 - dep_rate)
    return {
        "sales": round(sales, 2),
        "receivables": round(sales * rec_share, 2),
        "cogs": round(sales * (1 - margin), 2),
        "current_assets": ca,
        "ppe": ppe,
        "securities": sec,
        "total_assets": round(total_assets, 2),
        "depreciation": round(depreciation, 2),
        "sga": round(sales * sga_share, 2),
        "current_liabilities": round(total_assets * leverage * 0.55, 2),
        "long_term_debt": round(total_assets * leverage * 0.45, 2),
        "net_income": round(net_income, 2),
        "cash_flow_ops": round(cash_flow, 2),
    }


def build():
    companies = []
    for (name, sector, sales, growth, rec, margin, assets, mix, dep, sga,
         leverage, net_margin, cash_multiple) in PROFILES:
        sales_now = sales * (1 + growth)
        assets_now = assets * (1 + growth * 0.6)
        prior = year(sales, rec[0], margin[0], assets, mix[0], dep[0], sga[0],
                     leverage[0], sales * 0.06, sales * 0.07)
        current = year(sales_now, rec[1], margin[1], assets_now, mix[1],
                       dep[1], sga[1], leverage[1],
                       sales_now * net_margin,
                       sales_now * net_margin * cash_multiple)
        companies.append({"name": name, "sector": sector,
                          "prior": prior, "current": current})
    return {
        "note": "Made up sample data. Amounts in SGD thousands. "
                "Company names are invented.",
        "companies": companies,
    }


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "data" / "sample_companies.json"
    out.write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out} with {len(PROFILES)} companies.")
