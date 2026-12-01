"""Regresión independiente; los casos alterados son copias en memoria."""
import copy
import math
import unittest
from unittest.mock import patch
from side_b_independent_regression import (
    ROOT, DATASET, RANKS, DETAIL, HIST_TOL, ENGINE_TOL, token, percentiles, normalized_vectors,
    similarity, catalog_from_rows, order_candidates, select, reconstruct, read_csv, compare_history,
    build_report, check_integrity, markdown, index_reference,
)
from app_gradio import _independent_diagnostic


class IndependentRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios=reconstruct()
        cls.ranks=read_csv(ROOT/RANKS)
        cls.details=read_csv(ROOT/DETAIL)
        cls.report=build_report()

    def test_tfidf_single_query_and_empty_document(self):
        vectors,idf=normalized_vectors([["g_rock","g_pop"],["g_rock"],[]])
        self.assertAlmostEqual(idf["g_rock"],1+math.log(4/3))
        self.assertAlmostEqual(idf["g_pop"],1+math.log(4/2))
        expected=idf["g_rock"]/math.hypot(idf["g_rock"],idf["g_pop"])
        self.assertAlmostEqual(similarity(vectors[0],"g_rock",idf),expected,places=11)
        self.assertEqual(similarity(vectors[1],"g_rock",idf),1)
        self.assertEqual(similarity(vectors[2],"g_rock",idf),0)
        self.assertEqual(similarity(vectors[1],"g_unknown",idf),0)
        self.assertEqual(token("  HIP HOP "), "g_hip_hop")

    def test_percentile_average_ties(self):
        self.assertEqual(percentiles([10,20,20,30]),[.25,.625,.625,1.0])
        for values in ([],[1,-1],[math.nan,1]):
            with self.assertRaises(ValueError):
                percentiles(values)

    def test_catalog_excludes_unknown_popularity(self):
        rows=[]
        for i,v in enumerate(("0","5","5","", "-1")):
            rows.append(dict(recording_mbid=f"r{i}",artist_mbid=f"a{i}",recording_genres="",
                             duration_ms="",artist_listeners=v,artist_popularity_group="low_observed"))
        result=catalog_from_rows(rows)
        self.assertEqual([r["artist_mbid"] for r in result],["a0","a1","a2"])
        self.assertEqual([r["percentile"] for r in result],[1/3,2.5/3,2.5/3])

    def test_tie_breaks_and_zero_eligibility(self):
        # Exact binary fractions with w=.25: all three scores equal .375.
        rows=[dict(artist_mbid="c",similarity=.25,percentile=.75),
              dict(artist_mbid="b",similarity=.5,percentile=0),
              dict(artist_mbid="a",similarity=.5,percentile=0),
              dict(artist_mbid="z",similarity=0,percentile=1)]
        ranked=order_candidates(rows,.25)
        self.assertEqual([r["artist_mbid"] for r in ranked],["a","b","c"])

    def test_cap_and_relaxation_order(self):
        rows=[dict(artist_mbid=x,group="high_observed" if x!="f" else "low_observed") for x in "abcdef"]
        selected,relaxed=select(rows,5,True)
        self.assertTrue(relaxed)
        self.assertEqual([r["artist_mbid"] for r in selected],list("abfcd"))
        selected,relaxed=select(rows,5,False)
        self.assertFalse(relaxed)
        self.assertEqual([r["artist_mbid"] for r in selected],list("abcde"))
        selected,relaxed=select(rows[:2],10,True)
        self.assertFalse(relaxed)
        self.assertEqual(len(selected),2)

    def test_independent_reconstruction_does_not_call_motor(self):
        with patch("side_b_dashboard_core.SideBEngine.recommendations",side_effect=AssertionError("motor")), \
             patch("side_b_model_v0.load_catalog",side_effect=AssertionError("catálogo")), \
             patch("side_b_model_v0.greedy_cap_ranking",side_effect=AssertionError("cupos")), \
             patch("sklearn.feature_extraction.text.TfidfVectorizer.fit_transform",side_effect=AssertionError("tfidf")):
            actual=reconstruct()
        self.assertEqual(actual,self.scenarios)

    def test_all_positions_and_motor_candidates(self):
        r=self.report
        self.assertTrue(r["passed"],str(r["issues"][:5]))
        self.assertEqual((r["matched_positions"],r["matched_scenarios"],r["engine_candidate_checks"]),(476,48,992))
        self.assertEqual(r["relaxed_scenarios"],8)
        self.assertLessEqual(r["max_score_error"],HIST_TOL)
        self.assertLessEqual(r["max_similarity_error"],HIST_TOL)
        self.assertLessEqual(r["engine_max_numeric_error"],ENGINE_TOL)

    def test_latin_and_representation_denominators(self):
        for mode,total in (("original_con_muestreo",240),("solo_etiquetas_artista",236)):
            subset=[v for k,v in self.scenarios.items() if k[0]==mode]
            self.assertEqual(sum(len(v["ranked"]) for v in subset),total)
            for k,v in self.scenarios.items():
                if k[:2]==("solo_etiquetas_artista","latin"):
                    self.assertEqual((len(v["pool"]),len(v["ranked"])),(9,9))

    def test_detect_identity_score_and_similarity_changes(self):
        changed=copy.deepcopy(self.ranks)
        changed[0]["artist_mbid"]="id-alterado"
        changed[1]["ranking_score"]="0"
        changed[2]["content_similarity_proxy"]="NaN"
        result=compare_history(self.scenarios,changed,self.details)
        self.assertEqual({e["field"] for e in result["issues"]},
                         {"artist_mbid","ranking_score","content_similarity_proxy"})
        self.assertEqual(sum(r["historical_match"] for r in result["positions"]),473)

    def test_detect_duplicate_missing_and_relaxation_changes(self):
        with self.assertRaisesRegex(ValueError,"duplicada"):
            index_reference(self.ranks+[self.ranks[0]],True)
        details=copy.deepcopy(self.details)
        details[0]["cap_relaxed"]="True" if details[0]["cap_relaxed"]=="False" else "False"
        result=compare_history(self.scenarios,self.ranks[1:],details)
        self.assertIn("cap_relaxed",{e["field"] for e in result["issues"]})
        self.assertIn("posición histórica",{e["field"] for e in result["issues"]})

    def test_evidence_unchanged(self):
        before=check_integrity(ROOT)
        compare_history(self.scenarios,self.ranks,self.details)
        self.assertEqual(before,check_integrity(ROOT))
        self.assertTrue(all(r["expected"]==r["actual"] for r in before))

    def test_ui_and_report(self):
        self.assertIn("476/476",markdown(self.report))
        with patch("app_gradio.build_independent_report",return_value=self.report):
            note,table,issues=_independent_diagnostic()
        self.assertIn("APROBADA",note)
        self.assertEqual(len(table),48)
        self.assertTrue(issues.empty)


if __name__=="__main__":
    unittest.main()
