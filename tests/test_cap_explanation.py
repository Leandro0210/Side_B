"""Regresión de la trazabilidad contrafactual del cupo."""
import unittest
from collections import Counter
import pandas as pd
from side_b_dashboard_core import SideBEngine, REPRESENTATIONS
from side_b_cap_explanation import ROOT, compare, trace_pool, audit, explain
from app_gradio import _cap_choices, _cap_view, _cap_reset


class CapExplanationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine=SideBEngine(ROOT,review_token="")
        cls.rows,cls.summaries=audit(cls.engine)

    def test_historical_coverage_and_effect_totals(self):
        self.assertEqual(len(self.summaries),24)
        self.assertEqual(len(self.rows),24*72)
        counts=Counter(r["effect"] for r in self.rows)
        self.assertEqual((counts["incorporado"],counts["excluido"],
                          counts["asciende"]+counts["desciende"]),(36,36,42))
        self.assertEqual(sum(r["position_without"] is not None for r in self.rows)+
                         sum(r["position_with"] is not None for r in self.rows),476)

    def test_synthetic_cap_and_recovery(self):
        pool=pd.DataFrame({"artist_mbid":list("abcdef"),
                           "pop_group":["high_observed"]*5+["low_observed"],
                           "ranking_score":[6,5,4,3,2,1],
                           "content_similarity":[1]*6})
        events,chosen,relaxed,cap,n=trace_pool(pool,5)
        self.assertEqual((cap,n,relaxed),(2,3,True))
        self.assertEqual(chosen,list("abfcd"))
        self.assertEqual(events["c"]["first_pass"],"omitido_por_cupo")
        self.assertEqual(events["c"]["group_count_before"],2)
        self.assertEqual(events["c"]["second_pass"],"recuperado")
        self.assertEqual(events["c"]["relaxation_count_before"],2)
        self.assertEqual(events["e"]["second_pass"],"no_evaluado_lista_completa")

    def test_never_claim_cap_when_list_already_full(self):
        pool=pd.DataFrame({"artist_mbid":list("abcd"),
                           "pop_group":["low_observed","medium_observed","high_observed","high_observed"],
                           "ranking_score":[4,3,2,1],"content_similarity":[1]*4})
        events,chosen,relaxed,_,_=trace_pool(pool,3)
        self.assertEqual(chosen,list("abc"))
        self.assertFalse(relaxed)
        self.assertEqual(events["d"]["first_pass"],"no_evaluado_lista_completa")
        self.assertIsNone(events["d"]["group_count_before"])

    def test_all_eligible_traces_and_recovery_consistency(self):
        for r in self.rows:
            if not r["eligible"]:
                self.assertIsNone(r["score"])
                self.assertIsNone(r["position_without"])
                self.assertIsNone(r["position_with"])
            else:
                self.assertIsNotNone(r["score"])
            if r["first_pass"]=="omitido_por_cupo":
                self.assertGreaterEqual(r["group_count_before"],r["initial_cap"])
            if r["second_pass"]=="recuperado":
                self.assertTrue(r["relaxed"])
                self.assertIsNotNone(r["position_with"])
                self.assertGreaterEqual(r["relaxation_count_before"],r["initial_cap"])
            if r["effect"]=="excluido":
                self.assertEqual(r["first_pass"],"omitido_por_cupo")
        self.assertTrue(any(r["relaxed"] for r in self.summaries))
        self.assertTrue(any(r["second_pass"]=="recuperado" for r in self.rows))

    def test_real_example_electronic(self):
        rows,meta=compare(self.engine,"electronic","with_sampling","AB")
        by_name={r["artist_name"]:r for r in rows}
        b=by_name["Billy Idol"]
        self.assertEqual((b["position_without"],b["position_with"]),(7,None))
        self.assertIn("se omitió por cupo",explain(b,meta))
        d=by_name["De/Vision"]
        self.assertEqual((d["position_without"],d["position_with"]),(None,8))

    def test_other_k_values_and_no_mutation(self):
        before=self.engine.dataset_path.read_bytes()
        for rep in REPRESENTATIONS.values():
            for profile in self.engine.profiles:
                for pair in ("AB","CD"):
                    for k in (3,9,15,30):
                        rows,meta=compare(self.engine,profile,rep,pair,k)
                        self.assertEqual(sum(r["position_with"] is not None for r in rows),meta["target"])
                        self.assertEqual(meta["initial_cap"],(k+2)//3)
        self.assertEqual(before,self.engine.dataset_path.read_bytes())

    def test_invalid_pair_and_k(self):
        for pair,k in (("AD",10),("AB",0),("CD",31),("AB",True),("AB",3.5)):
            with self.assertRaises(ValueError):
                compare(self.engine,"rock","with_sampling",pair,k)

    def test_ui_selected_and_not_eligible(self):
        for label,rep in REPRESENTATIONS.items():
            choices=_cap_choices(label,"electronic","AB",10)
            self.assertEqual(len(choices),72)
            self.assertTrue(any("no elegible" in name for name,_ in choices))
            for name,aid in (choices[0],next(x for x in choices if "no elegible" in x[0])):
                note,table=_cap_view(label,"electronic","AB",10,aid)
                self.assertIn(label,note)
                self.assertIn("sin bloqueos de supervisión",note)
                self.assertEqual(len(table),72)
            selector,note,table=_cap_reset(label,"latin","CD",10)
            self.assertEqual(len(selector.choices),72)
            self.assertIn("latin",note)
            self.assertEqual(len(table),72)


if __name__=="__main__":
    unittest.main()
