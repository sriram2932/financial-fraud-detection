import unittest

from financial_fraud_detection.beneish import (
    assess,
    compute_indices,
    contributions,
    manipulation_probability,
    m_score,
    verdict,
)
from financial_fraud_detection.model import Company


def company(prior_overrides=None, current_overrides=None, name="Test Co"):
    base = {
        "sales": 1000, "receivables": 150, "cogs": 700,
        "current_assets": 400, "ppe": 400, "securities": 50,
        "total_assets": 1000, "depreciation": 44.44, "sga": 150,
        "current_liabilities": 275, "long_term_debt": 225,
        "net_income": 60, "cash_flow_ops": 60,
    }
    prior = dict(base, **(prior_overrides or {}))
    current = dict(base, **(current_overrides or {}))
    return Company.from_dict(
        {"name": name, "sector": "Testing", "prior": prior, "current": current}
    )


class TestIndices(unittest.TestCase):
    def test_unchanged_company_indices_are_neutral(self):
        indices = compute_indices(company())
        for name in ("DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI"):
            self.assertAlmostEqual(getattr(indices, name), 1.0, places=6)
        self.assertAlmostEqual(indices.TATA, 0.0, places=9)

    def test_neutral_company_scores_minus_2_48(self):
        self.assertAlmostEqual(m_score(compute_indices(company())), -2.48, places=6)

    def test_dsri_hand_calculation(self):
        # Receivables share of sales doubles: 15% to 30%.
        c = company(current_overrides={"receivables": 300})
        self.assertAlmostEqual(compute_indices(c).DSRI, 2.0, places=9)

    def test_gmi_above_one_when_margin_worsens(self):
        # Margin 30% prior, 20% current: GMI = 0.30 / 0.20 = 1.5.
        c = company(current_overrides={"cogs": 800})
        self.assertAlmostEqual(compute_indices(c).GMI, 1.5, places=9)

    def test_tata_is_profit_minus_cash_over_assets(self):
        c = company(current_overrides={"net_income": 110, "cash_flow_ops": 10})
        self.assertAlmostEqual(compute_indices(c).TATA, 0.10, places=9)

    def test_depi_above_one_when_depreciation_slows(self):
        # Prior rate 44.44/444.44 = 10%. Current charge halves the rate.
        c = company(current_overrides={"depreciation": 21.05})
        self.assertAlmostEqual(compute_indices(c).DEPI, 2.0, places=2)

    def test_sgi_is_sales_growth(self):
        c = company(current_overrides={"sales": 1400, "receivables": 210,
                                       "cogs": 980, "sga": 210})
        self.assertAlmostEqual(compute_indices(c).SGI, 1.4, places=9)

    def test_contributions_sum_to_score_gap(self):
        c = company(current_overrides={"receivables": 320, "sales": 1300,
                                       "cogs": 850, "net_income": 120,
                                       "cash_flow_ops": 10})
        indices = compute_indices(c)
        total = -2.48 + sum(contributions(indices).values())
        self.assertAlmostEqual(total, m_score(indices), places=9)

    def test_manipulation_pattern_flags(self):
        c = company(current_overrides={
            "sales": 1400, "receivables": 420, "cogs": 950,
            "current_assets": 380, "ppe": 350, "securities": 20,
            "total_assets": 1100, "depreciation": 20, "sga": 150,
            "current_liabilities": 400, "long_term_debt": 300,
            "net_income": 130, "cash_flow_ops": 10,
        })
        result = assess(c)
        self.assertEqual(result.verdict, "flagged")
        self.assertGreater(result.score, -1.78)
        self.assertTrue(result.flags)
        self.assertEqual(result.drivers[0][0], "DSRI")


class TestVerdictAndProbability(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(verdict(-1.77), "flagged")
        self.assertEqual(verdict(-1.78), "watch")
        self.assertEqual(verdict(-2.0), "watch")
        self.assertEqual(verdict(-2.22), "clear")
        self.assertEqual(verdict(-2.48), "clear")

    def test_probability_at_flag_line(self):
        # Phi(-1.78) is about 3.75%.
        self.assertAlmostEqual(manipulation_probability(-1.78), 0.0375, places=3)

    def test_probability_rises_with_score(self):
        scores = [-2.48, -2.22, -1.78, -1.0, 0.0]
        probs = [manipulation_probability(s) for s in scores]
        self.assertEqual(probs, sorted(probs))
        self.assertAlmostEqual(probs[-1], 0.5, places=9)


if __name__ == "__main__":
    unittest.main()
