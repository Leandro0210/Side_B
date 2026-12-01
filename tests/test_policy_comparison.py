"""Regresión de métricas, dominancia, gobernanza y presentación."""
import unittest
import matplotlib.pyplot as plt
from side_b_policy_comparison import ROOT, CRITERIA, GOVERNANCE, calculate, check_export, winners, dominates
from app_gradio import _policy_comparison_view, REPRESENTATIONS


class PolicyComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=calculate(ROOT)

    def tearDown(self):
        plt.close("all")

    def test_eight_rows_and_denominators(self):
        self.assertEqual(len(self.rows),8)
        for row in self.rows:
            self.assertEqual(row["total_positions"],60 if row["representation"]=="original_con_muestreo" else 59)
            self.assertTrue(0<=row["similarity_proxy"]<=1)
            self.assertTrue(0<=row["mean_distance"]<=1)
            self.assertTrue(0<=row["high_exposure_share"]<=1)
            self.assertLessEqual(row["unique_artists"],72)

    def test_all_criterion_winners_both_modes(self):
        for rep,high in (("original_con_muestreo","D"),("solo_etiquetas_artista","C")):
            rows=[r for r in self.rows if r["representation"]==rep]
            self.assertEqual([winners(rows,k) for k in CRITERIA],
                             [["C"],["B"],["B"],[high],["C"]])

    def test_dominance_frontier_and_no_cross_mode(self):
        for rep in ("original_con_muestreo","solo_etiquetas_artista"):
            rows=[r for r in self.rows if r["representation"]==rep]
            self.assertEqual([r["policy"][0] for r in rows if r["pareto_optimal"]=="true"],list("BCD"))
            self.assertEqual(rows[0]["dominated_by"],"B|C|D")
            self.assertTrue(all(dominates(r,rows[0]) for r in rows[1:]))
            self.assertFalse(dominates(rows[1],rows[1]))
        with self.assertRaises(ValueError):
            dominates(self.rows[0],self.rows[4])

    def test_ties_and_invalid_criterion(self):
        a=dict(self.rows[0])
        b=dict(a,policy="B_test")
        self.assertEqual(winners([a,b],"similarity_proxy"),["A","B"])
        with self.assertRaises(ValueError):
            winners([a],"unknown")

    def test_original_metrics_exact(self):
        rows=self.rows[:4]
        self.assertEqual([r["similarity_proxy"] for r in rows],[.31043,.325951,.339983,.335616])
        self.assertEqual([r["unique_artists"] for r in rows],[41,46,45,45])
        self.assertEqual([r["low_positions"] for r in rows],[14,19,24,22])
        self.assertEqual([round(r["mean_distance"],3) for r in rows],[.259,.081,.200,.170])
        self.assertEqual([round(100*r["high_exposure_share"],2) for r in rows],[61.00,43.12,26.21,26.04])

    def test_saved_export_and_governance(self):
        check_export(ROOT,self.rows)
        for key in ("oyentes","artistas","responsable","auditor","reclamación","No activar automáticamente"):
            self.assertIn(key,GOVERNANCE)
        for criterion in CRITERIA.values():
            self.assertTrue(all(criterion[k] for k in ("benefit","tradeoff","review")))

    def test_ui_all_criteria_both_representations(self):
        for name,mode in REPRESENTATIONS.items():
            rep="original_con_muestreo" if mode=="with_sampling" else "solo_etiquetas_artista"
            rows=[r for r in self.rows if r["representation"]==rep]
            for criterion in CRITERIA:
                fig,table,note=_policy_comparison_view(name,criterion)
                self.assertEqual(len(table),4)
                self.assertIn(name,fig.axes[0].get_title())
                self.assertIn("Política destacada según el criterio: "+", ".join(winners(rows,criterion)),note)
                self.assertIn("no se elige automáticamente",note)
                self.assertEqual(table["No dominada"].tolist(),["No","Sí","Sí","Sí"])
                plt.close(fig)


if __name__=="__main__":
    unittest.main()
