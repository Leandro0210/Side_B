"""Guardas de retirada de evidencia humana de la edición pública."""
from pathlib import Path
import unittest
from app_gradio import _evaluation_note
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]

class TestExploratoryStudy(unittest.TestCase):
    def test_withdrawn_csv_absent(self):
        self.assertFalse((ROOT / "data/estudio_v08/resumen_grupal.csv").exists())

    def test_no_human_results_rendered(self):
        source = (ROOT / "app_gradio.py").read_text(encoding="utf-8")
        self.assertNotIn("_study_summary", source)
        self.assertNotIn("ENGINE.evaluation()", source)

    def test_local_evaluation_is_not_disclosed(self):
        note = _evaluation_note(pd.DataFrame({"secret": ["PRIVATE_TEST_ONLY"]}))
        self.assertIn("retirada", note)
        self.assertNotIn("PRIVATE_TEST_ONLY", note)
        self.assertEqual(note, _evaluation_note(pd.DataFrame()))

if __name__ == "__main__":
    unittest.main()
