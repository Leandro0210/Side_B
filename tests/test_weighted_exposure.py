"""Pruebas de exposición ponderada y presentación de los rankings históricos."""
import math
import unittest
import matplotlib.pyplot as plt

from side_b_weighted_exposure import (ROOT, calculate, position_weight, summarize,
                                     validate_historical, check_exports)
from app_gradio import _weighted_view, REPRESENTATIONS


class WeightedExposureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.by_profile, cls.overall = calculate(ROOT)

    def tearDown(self):
        plt.close("all")

    def test_discount_and_invalid_rank(self):
        self.assertEqual(position_weight(1), 1.0)
        self.assertAlmostEqual(position_weight(2), 1/math.log2(3))
        self.assertTrue(all(position_weight(r) > position_weight(r+1) for r in range(1,10)))
        for rank in (0,-1,1.5,True):
            with self.assertRaises(ValueError):
                position_weight(rank)

    def test_toy_ranking_equal_counts_different_exposure(self):
        rows = [{"group":"high_observed","position":1}, {"group":"low_observed","position":2}]
        result = {r["group"]:r for r in summarize(rows)}
        self.assertEqual(result["high_observed"]["count_share"], .5)
        self.assertAlmostEqual(result["high_observed"]["exposure_share"], 1/(1+position_weight(2)))
        self.assertEqual(result["medium_observed"]["exposure_share"], 0)

    def test_scenarios_normalize_and_keep_denominators(self):
        self.assertEqual(len(self.by_profile),144)
        self.assertEqual(len(self.overall),24)
        for table in (self.by_profile, self.overall):
            for i in range(0,len(table),3):
                rows = table[i:i+3]
                self.assertEqual(sum(r["positions"] for r in rows), rows[0]["total_positions"])
                self.assertAlmostEqual(sum(r["count_share"] for r in rows),1)
                self.assertAlmostEqual(sum(r["exposure_share"] for r in rows),1)
                self.assertAlmostEqual(sum(r["weight_sum"] for r in rows),rows[0]["total_weight"])
        for row in self.overall:
            self.assertEqual(row["total_positions"],60 if row["representation"]=="original_con_muestreo" else 59)

    def test_reproduce_teacher_and_alternative(self):
        expected = {"original_con_muestreo":[61.00,43.12,26.21,26.04],
                    "solo_etiquetas_artista":[60.24,45.44,26.00,26.95]}
        for rep, values in expected.items():
            actual = [round(100*r["exposure_share"],2) for r in self.overall
                      if r["representation"]==rep and r["group"]=="high_observed"]
            self.assertEqual(actual,values)

    def test_historical_crosscheck_and_exports(self):
        validate_historical(ROOT,self.by_profile,self.overall)
        check_exports(ROOT,(self.by_profile,self.overall))

    def test_ui_historical_representation_and_profile(self):
        for name, mode in REPRESENTATIONS.items():
            fig, table, note = _weighted_view(name,"Todos los perfiles")
            self.assertEqual(len(table),12)
            self.assertIn(name,fig.axes[0].get_title())
            self.assertIn("no representa clics",note)
            high = table[table["Tercil"]=="Alta"]
            expected = [61.00,43.12,26.21,26.04] if mode=="with_sampling" else [60.24,45.44,26.00,26.95]
            self.assertEqual(high["% exposición ponderada"].tolist(),expected)
            _, table, _ = _weighted_view(name,"latin")
            self.assertEqual(set(table["Total puestos"]), {10 if mode=="with_sampling" else 9})


if __name__ == "__main__":
    unittest.main()
