"""Pruebas de registro y control de acceso futuro; sin red."""
import copy
import unittest
from unittest.mock import patch
from side_b_governance import ROOT, load, validate
from app_gradio import _governance_view
from collect_side_b import APIClient, LB_BASE


class GovernanceTests(unittest.TestCase):
    def setUp(self):
        self.record=load()

    def test_inventory_and_roles(self):
        self.assertEqual(validate(self.record),{"stakeholders":9,"activities":7,"columns":27,
                                                "groups":6,"sources":9,"controls":5})

    def test_no_authorizations_inferred(self):
        for key in ("participation_verified","commercial_authorized","public_deployment_authorized","legal_clearance"):
            altered=copy.deepcopy(self.record)
            altered[key]=True
            with self.assertRaises(ValueError):
                validate(altered)

    def test_invalid_raci(self):
        self.record["raci"][0]["developer"]="A"
        with self.assertRaisesRegex(ValueError,"RACI"):
            validate(self.record)

    def test_missing_field_and_license(self):
        for kind in ("field","license"):
            altered=copy.deepcopy(self.record)
            if kind=="field":
                altered["field_groups"][0]["fields"].pop()
            else:
                altered["field_groups"][1]["license"]="CC0"
            with self.assertRaises(ValueError):
                validate(altered)

    def test_incomplete_source_and_pending_controls(self):
        for kind in ("terms","control"):
            altered=copy.deepcopy(self.record)
            if kind=="terms":
                next(r for r in altered["sources"] if r["id"]=="LB_TERMS")["status"]="documentacion_oficial_consultada"
            else:
                altered["controls"][-1]["state"]="cerrado"
            with self.assertRaises(ValueError):
                validate(altered)

    def test_ui_governance(self):
        note,actors,raci,inventory,controls=_governance_view()
        self.assertEqual([len(x) for x in (actors,raci,inventory,controls)],[9,7,6,5])
        self.assertIn("no dictamen jurídico",note)
        self.assertIn("participación externa no verificada",note)

    def test_listenbrainz_spacing_and_reset(self):
        client=APIClient("contact@example.org")
        now=[100.0]
        waits=[]
        def sleep(seconds):
            waits.append(seconds)
            now[0]+=seconds
        class Response:
            status_code=200
            def __init__(self,headers):
                self.headers=headers
            def raise_for_status(self):
                pass
            def json(self):
                return []
        with patch("collect_side_b.time.monotonic",side_effect=lambda:now[0]), \
             patch("collect_side_b.time.sleep",side_effect=sleep), \
             patch.object(client.session,"request",side_effect=[
                 Response({}),Response({"X-RateLimit-Remaining":"0","X-RateLimit-Reset-In":"5"}),Response({})]):
            for _ in range(3):
                client.request("POST",LB_BASE+"/popularity/artist",json={})
        self.assertEqual(len(waits),2)
        self.assertAlmostEqual(waits[0],1.5)
        self.assertAlmostEqual(waits[1],5.1)


if __name__=="__main__":
    unittest.main()
