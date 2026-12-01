"""Regresión de prioridades, trazabilidad y límites de aceptación."""
import copy
import unittest
from side_b_residual_risks import ROOT, ALL_CHECKS, load, validate, evaluate, markdown, technical_checks
from app_gradio import _residual_table, _residual_detail


class ResidualRiskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record=load()
        cls.actual=evaluate()

    def test_initial_and_residual_priority(self):
        rows=validate(self.record)
        self.assertEqual(len(rows),11)
        self.assertEqual({r["id"] for r in rows if r["residual_priority"]>=15},
                         {"R01","R02","R06","R08","R11"})
        for r in rows:
            self.assertEqual(r["residual_priority"],r["initial_probability"]*r["initial_impact"])
            self.assertEqual(r["estimate_status"],"PROVISIONAL_SIN_REESTIMACION")

    def test_reject_arbitrary_reduction(self):
        modified=copy.deepcopy(self.record)
        modified["risks"][0]["residual_probability"]-=1
        modified["risks"][0]["residual_priority"]=12
        with self.assertRaisesRegex(ValueError,"reestimar"):
            validate(modified)

    def test_reject_fabricated_approval_and_criteria(self):
        for kind in ("approved","decision","gate","missing"):
            modified=copy.deepcopy(self.record)
            if kind=="approved":
                modified["approved"]=True
            elif kind=="decision":
                modified["risks"][0]["decision"]="ACEPTADO"
            elif kind=="gate":
                modified["risks"][0]["closure_criteria"][0]["verified"]=True
            else:
                modified["risks"][0]["closure_criteria"].pop()
            with self.assertRaises(ValueError):
                validate(modified)

    def test_technical_failure_not_hidden(self):
        checks=[{"id":k,"status":"FALLA" if k=="traza_cupos" else "OK"} for k in ALL_CHECKS]
        report=evaluate(checks=checks)
        rows={r["id"]:r for r in report["risks"]}
        self.assertEqual(rows["R01"]["control_status"],"FALLA")
        self.assertEqual(rows["R11"]["control_status"],"FALLA")
        self.assertEqual(report["summary"]["failed_controls"],1)
        self.assertFalse(report["public_deployment_authorized"])

    def test_green_controls_cannot_close_risks(self):
        report=evaluate(checks=[{"id":k,"status":"OK"} for k in ALL_CHECKS])
        self.assertEqual(report["summary"]["pending_criteria"],22)
        self.assertEqual(report["summary"]["closed"],0)
        self.assertFalse(report["public_deployment_authorized"])
        self.assertTrue(all(not r["closed"] for r in report["risks"]))

    def test_missing_controls_not_assumed_ok(self):
        report=evaluate(checks=[])
        self.assertTrue(all(r["control_status"]=="PENDIENTE" for r in report["risks"]))
        self.assertEqual(report["summary"]["pending_controls"],len(ALL_CHECKS))
        with self.assertRaises(ValueError):
            evaluate(checks=[{"id":"inventado","status":"OK"}])

    def test_real_controls_and_report(self):
        self.assertEqual(self.actual["summary"]["failed_controls"],0)
        self.assertEqual(self.actual["summary"]["total"],11)
        self.assertEqual(self.actual["summary"]["closed"],0)
        self.assertEqual(self.actual["summary"]["pending_criteria"],22)
        self.assertIn("NO autorizado",markdown(self.actual))
        states={c["id"]:c["status"] for r in self.actual["risks"] for c in r["controls"]}
        for k in ("calidad_faltantes","comparacion_multicriterio","traza_cupos","gobernanza","reclamaciones_sinteticas"):
            self.assertEqual(states[k],"OK")
        self.assertEqual(states["evidencia_humana"],"PENDIENTE")

    def test_ui_and_evidence(self):
        table=_residual_table()
        self.assertEqual(len(table),11)
        self.assertTrue((table["Prioridad inicial"]==table["Residual provisional"]).all())
        for r in self.record["risks"]:
            note,gates=_residual_detail(r["id"])
            self.assertEqual(len(gates),2)
            self.assertEqual(gates["Estado"].tolist(),["Pendiente","Pendiente"])
            self.assertIn("No se afirma reducción cuantificada",note)


if __name__=="__main__":
    unittest.main()
