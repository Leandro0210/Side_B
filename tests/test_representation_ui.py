"""Regresión de la coherencia entre el artículo y las representaciones de Gradio."""
import unittest
import matplotlib.pyplot as plt
from app_gradio import (
    ENGINE, POL_A, POL_C, REPRESENTATION, REPRESENTATIONS,
    _audit_cards, _audit_both_scenarios, _overall_data, _overall_figure,
    _compare, _discover_view, _explain, _robustness, create_app,
)

ORIGINAL = next(k for k,v in REPRESENTATIONS.items() if v == "with_sampling")
ALTERNATIVE = next(k for k,v in REPRESENTATIONS.items() if v == "artist_only")


class RepresentationPresentationTests(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_paper_is_default_in_all_selectors(self):
        self.assertEqual(REPRESENTATION, ORIGINAL)
        app = create_app()
        choices = [c["props"] for c in app.config["components"]
                   if c.get("type") in ("radio", "dropdown")
                   and c.get("props", {}).get("label") in
                   ("Origen de etiquetas", "Etiquetas", "Representación",
                    "Representación del resultado histórico")]
        self.assertEqual(len(choices), 5)
        self.assertTrue(all(c["value"] == ORIGINAL for c in choices))
        # El contexto de reclamación no debe inventar una representación.
        complaint = [c["props"] for c in app.config["components"]
                     if c.get("type") == "dropdown" and c.get("props", {}).get("label") ==
                     "Representación de la reclamación (opcional)"]
        self.assertEqual(len(complaint), 1)
        self.assertEqual(complaint[0]["value"], "Sin especificar")
        self.assertEqual({value for _, value in complaint[0]["choices"]},
                         {"Sin especificar", *REPRESENTATIONS.values()})

    def test_both_cards_and_historical_chart(self):
        for name, total, a, c, reduction, label in (
            (ORIGINAL, 60, 36, 18, "30.00", "paper"),
            (ALTERNATIVE, 59, 34, 18, "27.12", "robustez"),
        ):
            with self.subTest(name=name):
                data = _overall_data(name)
                self.assertEqual(data.total_positions.tolist(), [total]*4)
                self.assertEqual(int(data.iloc[0].positions_high_observed), a)
                self.assertEqual(int(data.iloc[2].positions_high_observed), c)
                cards = _audit_cards(name)
                for value in (f"{a}/{total}", f"{c}/{total}", reduction, label):
                    self.assertIn(value, cards)
                ax = _overall_figure(name).axes[0]
                self.assertIn(label, ax.get_title())
                self.assertEqual([int(b.get_height()) for b in ax.containers[2]], 
                                 data.positions_high_observed.tolist())
                for row in data.itertuples(index=False):
                    policy = next(p for p in (POL_A, POL_C) if p.startswith(row.policy[0])) if row.policy[0] in "AC" else None
                    if policy is None:
                        continue
                    rankings = [ENGINE.recommendations(profile,policy,REPRESENTATIONS[name],10)[0]
                                for profile in ENGINE.profiles]
                    self.assertEqual(sum(len(r) for r in rankings), total)
                    self.assertEqual(sum(int((r.pop_group=="high_observed").sum()) for r in rankings),
                                     int(row.positions_high_observed))
        table = _audit_both_scenarios()
        for value in ("36/60", "18/60", "34/59", "18/59", "nueve candidatos"):
            self.assertIn(value, table)

    def test_latin_comparison_uses_actual_denominator_and_labels(self):
        for name, n, label in ((ORIGINAL,10,"paper"),(ALTERNATIVE,9,"robustez")):
            summary, fig, note, metrics, detail = _compare("latin",POL_A,POL_C,name,10)
            self.assertIn(f"/ {n}</span>",summary)
            self.assertIn(label,fig.axes[0].get_title())
            self.assertIn(label,note)
            self.assertEqual(len(detail),2*n)
            self.assertTrue(all(label in value for value in metrics["Representación"]))
            self.assertTrue(all(label in value for value in detail["Representación"]))
            robust = _robustness("latin",name)
            self.assertEqual(robust["Recomendaciones"].tolist(),[n]*4)

    def test_discovery_and_explanation_identify_vector(self):
        for name, label in ((ORIGINAL,"paper"),(ALTERNATIVE,"robustez")):
            cards, note, fig, selector, cleared = _discover_view("latin","Descubrir música menos conocida",name,10)
            self.assertIn(label,note)
            self.assertIn(label,fig.axes[0].get_title())
            self.assertEqual(cleared,"")
            explanation = _explain("latin","Descubrir música menos conocida",name,10,selector.value)
            self.assertIn(label,explanation)
            self.assertIn("TF-IDF",explanation)
            self.assertIn("etiqueta de muestreo",explanation)


if __name__ == "__main__":
    unittest.main()
