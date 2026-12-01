"""Validación de distancia distributiva, referencias y presentación."""
import math
import tempfile
import unittest
from pathlib import Path
from shutil import copyfile
import matplotlib.pyplot as plt

from side_b_distributive_distance import (
    ROOT, GROUPS, ELIGIBLE_SOURCE, calculate, total_variation, check_exports,
)
from app_gradio import _distributive_view, REPRESENTATIONS, ENGINE


class DistributiveDistanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles, cls.overall = calculate(ROOT)

    def tearDown(self):
        plt.close("all")

    def test_total_variation_examples(self):
        self.assertEqual(total_variation([.2,.4,.4],[.2,.4,.4]),0)
        self.assertAlmostEqual(total_variation([.3,.3,.4],[.2,.4,.4]),.1)
        self.assertEqual(total_variation([1,0,0],[0,0,1]),1)
        self.assertAlmostEqual(total_variation([0,.5,.5],[.2,.4,.4]),
                               total_variation([.2,.4,.4],[0,.5,.5]))

    def test_reject_invalid_distributions(self):
        for bad in ([.3,.3,.3],[-.1,.6,.5],[float("nan"),.5,.5],[1,0]):
            with self.assertRaises(ValueError):
                total_variation(bad,[.2,.4,.4])

    def test_matches_teacher_and_alternative(self):
        expected = {"original_con_muestreo":[.259,.081,.200,.170],
                    "solo_etiquetas_artista":[.225,.091,.197,.178]}
        for rep, values in expected.items():
            rows = [r for r in self.overall if r["representation"]==rep]
            self.assertEqual([round(r["mean_distance"],3) for r in rows],values)
            self.assertTrue(min(rows,key=lambda r:r["mean_distance"])["policy"].startswith("B_"))

    def test_48_scenarios_and_equal_weight_means(self):
        self.assertEqual(len(self.profiles),48)
        self.assertEqual(len(self.overall),8)
        for row in self.profiles:
            self.assertTrue(0<=row["distance"]<=1)
            for prefix in ("eligible_share_","exposure_share_"):
                self.assertAlmostEqual(sum(row[prefix+g] for g in GROUPS),1)
        for row in self.overall:
            subset = [r for r in self.profiles if all(r[k]==row[k] for k in ("representation","policy"))]
            self.assertEqual(len(subset),6)
            self.assertAlmostEqual(row["mean_distance"],sum(r["distance"] for r in subset)/6)
            average_distance = total_variation([row["exposure_share_"+g] for g in GROUPS],
                                               [row["eligible_share_"+g] for g in GROUPS])
            self.assertLessEqual(average_distance,row["mean_distance"]+1e-9)

    def test_eligible_pool_reproduced_from_engine(self):
        for r in self.profiles:
            mode = "with_sampling" if r["representation"]=="original_con_muestreo" else "artist_only"
            pool = ENGINE.available(r["profile"],mode)
            self.assertEqual(len(pool),r["eligible_total"])
            for g in GROUPS:
                self.assertEqual(int((pool.pop_group==g).sum()),r["eligible_"+g])
                if r["eligible_"+g]==0:
                    self.assertEqual(r["exposure_share_"+g],0)

    def test_reject_corrupted_eligibility(self):
        from side_b_weighted_exposure import SOURCE
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in (SOURCE, ELIGIBLE_SOURCE, "data/robustez_v0_2/robustness_overall.csv"):
                (root/name).parent.mkdir(parents=True,exist_ok=True)
                copyfile(ROOT/name,root/name)
            path=root/ELIGIBLE_SOURCE
            import csv
            with path.open(encoding="utf-8-sig",newline="") as f:
                rows=list(csv.DictReader(f))
            rows[0]["eligible_low_observed"]="999"
            with path.open("w",encoding="utf-8",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError,"Conteos elegibles"):
                calculate(root)

    def test_exports(self):
        check_exports(ROOT,(self.profiles,self.overall))

    def test_ui_profiles_and_representations(self):
        for name, mode in REPRESENTATIONS.items():
            fig, dist, table, note = _distributive_view(name)
            self.assertEqual(len(table),12)
            self.assertIn(name,fig.axes[0].get_title())
            self.assertIn(name,dist.axes[0].get_title())
            self.assertIn("no la distancia",note)
            self.assertIn("no equidad universal",note)
            high=table[table["Tercil"]=="Alta"]
            expected=.081267 if mode=="with_sampling" else .091215
            self.assertAlmostEqual(high.loc[high["Política"]=="B","Distancia de política"].iloc[0],expected,places=6)
            _,_,specific,note = _distributive_view(name,"latin")
            self.assertEqual(len(specific),12)
            self.assertEqual(set(specific["Total elegibles"]),{12 if mode=="with_sampling" else 9})
            self.assertIn("latin",note)


if __name__ == "__main__":
    unittest.main()
