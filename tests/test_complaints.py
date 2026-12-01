"""Pruebas de expedientes sintéticos aislados y controles locales."""
import json
import tempfile
import unittest
from pathlib import Path
from datetime import timedelta
from unittest.mock import patch
from side_b_dashboard_core import SideBEngine, POLICIES
from side_b_complaints import (ROOT, ComplaintStore, CATEGORIES, EVIDENCE, OUTCOMES,
                              CONTEXT_NONE, clean_reason, utc_now)
from app_gradio import _complaint_register, _complaint_transition, _complaint_history

TOKEN="CLAVE_SINTETICA_DE_PRUEBA_2026"
REASON="Justificación técnica sintética de prueba"


class ComplaintTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine=SideBEngine(ROOT,review_token=TOKEN)

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"cases.json"
        self.store=ComplaintStore(self.engine,self.path)

    def register(self,category="Género musical incorrecto",token=TOKEN):
        return self.store.register(category,"rock","artist_only",list(POLICIES)[0],CONTEXT_NONE,token)

    def action(self,cid,action,outcome="",token=TOKEN):
        return self.store.transition(cid,action,REASON,EVIDENCE[0],outcome,token)

    def test_read_write_require_key(self):
        for token in ("","incorrecta"):
            with self.assertRaises(PermissionError): self.register(token=token)
            with self.assertRaises(PermissionError): self.store.history(token)
            with self.assertRaises(PermissionError): self.store.cases(token)
        self.assertFalse(self.path.exists())
        locked=ComplaintStore(SideBEngine(ROOT,review_token=""),self.path)
        with self.assertRaises(PermissionError): locked.cases(TOKEN)

    def test_priorities_and_unique_ids(self):
        ids=[self.register(c) for c in CATEGORIES]
        self.assertEqual(len(set(ids)),7)
        for r in self.store.cases(TOKEN):
            self.assertEqual(r["priority"],CATEGORIES[r["category"]])
            self.assertEqual(r["state"],"Escalado" if r["priority"] in ("Alta","Crítica") else "Pendiente")

    def test_ordinary_resolution_and_reopening(self):
        cid=self.register()
        self.assertEqual(self.action(cid,"Iniciar revisión"),"En revisión")
        self.assertEqual(self.action(cid,"Resolver",OUTCOMES[0]),"Resuelto")
        self.assertEqual(self.action(cid,"Reabrir"),"Reabierto")
        self.assertEqual(self.store.cases(TOKEN)[0]["outcome"],"")
        events=self.store.history(TOKEN,cid)
        self.assertEqual(len(events),4)
        self.assertEqual(events[2]["outcome"],OUTCOMES[0])
        self.assertEqual(events[3]["previous_mac"],events[2]["mac"])

    def test_mandatory_escalation_after_reopen(self):
        cid=self.register("Exposición de información privada")
        self.action(cid,"Resolver",OUTCOMES[-1])
        self.action(cid,"Reabrir")
        for action in ("Iniciar revisión","Resolver"):
            with self.assertRaises(ValueError): self.action(cid,action,OUTCOMES[-1] if action=="Resolver" else "")
        self.assertEqual(self.action(cid,"Escalar"),"Escalado")

    def test_invalid_transitions_and_resolution(self):
        cid=self.register()
        with self.assertRaises(ValueError): self.action(cid,"Resolver",OUTCOMES[0])
        self.action(cid,"Iniciar revisión")
        with self.assertRaises(ValueError): self.action(cid,"Resolver")
        with self.assertRaises(ValueError): self.action(cid,"Escalar",OUTCOMES[0])
        before=self.path.read_bytes()
        with self.assertRaisesRegex(PermissionError,"Clave de supervisión incorrecta"):
            self.action(cid,"Resolver",OUTCOMES[0],token="wrong")
        self.assertEqual(before,self.path.read_bytes())
        self.assertEqual(len(self.store.history(TOKEN)),2)

    def test_input_minimization_and_context(self):
        for text in ("=SUM(1000)","Contacto foo@example.org","Teléfono 123456789",
                     "Línea con\nsalto de control","Ver https://example.org","corto"):
            with self.assertRaises(ValueError): clean_reason(text)
        with self.assertRaises(ValueError):
            self.store.register(list(CATEGORIES)[0],"inventado",CONTEXT_NONE,CONTEXT_NONE,CONTEXT_NONE,TOKEN)
        with self.assertRaises(ValueError):
            self.store.register(list(CATEGORIES)[0],CONTEXT_NONE,CONTEXT_NONE,CONTEXT_NONE,"unknown",TOKEN)
        self.assertFalse(self.path.exists())

    def test_tampering_stops_read_and_append(self):
        cid=self.register()
        rows=json.loads(self.path.read_text(encoding="utf-8"))
        rows[0]["state"]="Resuelto"
        self.path.write_text(json.dumps(rows),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"integridad"): self.store.history(TOKEN)
        with self.assertRaisesRegex(ValueError,"integridad"): self.register()
        with self.assertRaisesRegex(ValueError,"integridad"): self.action(cid,"Reabrir")

    def test_deadline_and_reopening(self):
        start=utc_now()
        with patch("side_b_complaints.utc_now",return_value=start):
            cid=self.register("Posible sesgo sistemático")
        with patch("side_b_complaints.utc_now",return_value=start+timedelta(hours=25)):
            self.assertTrue(self.store.cases(TOKEN)[0]["overdue"])
            self.action(cid,"Resolver",OUTCOMES[-1])
            self.assertFalse(self.store.cases(TOKEN)[0]["overdue"])
            self.action(cid,"Reabrir")
            self.assertFalse(self.store.cases(TOKEN)[0]["overdue"])

    def test_no_effect_on_scientific_rankings(self):
        before=self.engine.recommendations("rock",list(POLICIES)[0],"artist_only")[0]
        digest=self.engine.dataset_path.read_bytes()
        cid=self.register()
        self.action(cid,"Iniciar revisión")
        self.action(cid,"Resolver",OUTCOMES[0])
        after=self.engine.recommendations("rock",list(POLICIES)[0],"artist_only")[0]
        self.assertTrue(before.equals(after))
        self.assertEqual(digest,self.engine.dataset_path.read_bytes())

    def test_ui_auth_and_history(self):
        with patch("app_gradio.COMPLAINTS",self.store):
            args=(list(CATEGORIES)[0],"rock","artist_only",list(POLICIES)[0],CONTEXT_NONE)
            msg,summary,history,cid,_=_complaint_register(*args,"bad")
            self.assertTrue(summary.empty)
            self.assertEqual(cid,"")
            msg,summary,history,cid,_=_complaint_register(*args,TOKEN)
            self.assertEqual(len(summary),1)
            self.assertEqual(len(history),1)
            msg,summary,history,_=_complaint_transition(cid,"Iniciar revisión",REASON,EVIDENCE[0],"",TOKEN)
            self.assertEqual(len(history),2)
            msg,summary,history,_=_complaint_history(cid,"bad")
            self.assertTrue(summary.empty and history.empty)
            msg,summary,history,_=_complaint_history(cid,TOKEN)
            self.assertEqual(len(history),2)


if __name__=="__main__":
    unittest.main()
