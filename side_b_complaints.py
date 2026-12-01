"""Expedientes locales de reclamación, separados de las evidencias científicas."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
import threading
import uuid

from side_b_dashboard_core import SideBEngine, POLICIES, REPRESENTATIONS

ROOT = Path(__file__).resolve().parent
CATEGORIES = {
    "Grabación ilustrativa incorrecta": "Baja",
    "Género musical incorrecto": "Media",
    "Exclusión injustificada por cupo": "Media",
    "Posible sesgo sistemático": "Alta",
    "Incumplimiento de licencias": "Alta",
    "Exposición de información privada": "Crítica",
    "Manipulación de registros de auditoría": "Crítica",
}
TARGET_HOURS = {"Baja":72, "Media":48, "Alta":24, "Crítica":4}
STATES = ("Pendiente","En revisión","Escalado","Resuelto","Reabierto")
ACTIONS = ("Iniciar revisión","Escalar","Resolver","Reabrir")
OUTCOMES = ("Corrección propuesta","Sin cambio justificado","Contención y seguimiento")
EVIDENCE = ("Metadatos del catálogo","Traza contrafactual","Métricas y pruebas",
            "Fuentes oficiales de datos","Registro de supervisión","Incidente verificado localmente")
ROLES = {"Pendiente":"Supervisor local","En revisión":"Supervisor local",
         "Escalado":"Responsable y auditor (roles propuestos)","Resuelto":"Responsable local",
         "Reabierto":"Supervisor local"}
CONTEXT_NONE = "Sin especificar"
def utc_now():
    return datetime.now(timezone.utc)


def clean_reason(value):
    value=str(value or "").strip()
    if not 10<=len(value)<=400 or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Justificación técnica de 10 a 400 caracteres, en una sola línea")
    if value.startswith(("=","+","-","@")) or re.search(r"@|https?://|www\.|[<>]|(?:\d[\s().+\-]*){7,}",value,re.I):
        raise ValueError("No incluir contactos, enlaces, identificadores privados ni fórmulas")
    return value


def next_state(state,action,priority):
    critical=priority in ("Alta","Crítica")
    allowed={
        "Pendiente":{"Iniciar revisión":"En revisión","Escalar":"Escalado"},
        "En revisión":{"Escalar":"Escalado","Resolver":"Resuelto"},
        "Escalado":{"Resolver":"Resuelto"},
        "Resuelto":{"Reabrir":"Reabierto"},
        "Reabierto":{"Escalar":"Escalado"} if critical else
                    {"Iniciar revisión":"En revisión","Escalar":"Escalado"},
    }
    if state not in allowed or action not in allowed[state]:
        raise ValueError("Transición de estado no permitida")
    if critical and action=="Resolver" and state!="Escalado":
        raise ValueError("Los casos altos o críticos requieren escalamiento")
    return allowed[state][action]


class ComplaintStore:
    """Registro HMAC local. Una instancia por proceso; no autentica identidades."""
    def __init__(self, engine, path=None):
        self.engine=engine
        self.path=Path(path) if path is not None else engine.root/"data/supervision/reclamaciones.json"
        self.lock=threading.RLock()

    def _authorize(self,token):
        self.engine._require_token(token)

    def _mac(self,event):
        key=hashlib.sha256(("SIDE_B_COMPLAINT_CHAIN_V1|"+self.engine.review_token).encode()).digest()
        payload=json.dumps({k:v for k,v in event.items() if k!="mac"},sort_keys=True,
                           ensure_ascii=False,separators=(",",":")).encode()
        return hmac.new(key,payload,hashlib.sha256).hexdigest()

    def _read(self):
        if not self.path.exists():
            return []
        try:
            rows=json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(rows,list):
                raise ValueError()
            previous="GENESIS"
            for index,event in enumerate(rows,1):
                if (not isinstance(event,dict) or event.get("sequence")!=index or
                    event.get("previous_mac")!=previous or
                    not hmac.compare_digest(event.get("mac",""),self._mac(event))):
                    raise ValueError()
                previous=event["mac"]
            return rows
        except (ValueError,TypeError,KeyError,UnicodeError) as exc:
            raise ValueError("Fallo de integridad del registro de reclamaciones; no sobrescribir") from exc

    def _append(self,rows,event):
        event=dict(sequence=len(rows)+1,timestamp_utc=utc_now().isoformat(),
                   previous_mac=rows[-1]["mac"] if rows else "GENESIS",**event)
        event["mac"]=self._mac(event)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(prefix=".sideb_complaints_",suffix=".json",dir=self.path.parent)
        try:
            with os.fdopen(fd,"w",encoding="utf-8") as f:
                json.dump(rows+[event],f,ensure_ascii=False,indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp,self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        return event

    @staticmethod
    def _cases(rows):
        cases={}
        for event in rows:
            cid=event["case_id"]
            if event["action"]=="Registrar":
                cases[cid]=dict(event,cycle_started=event["timestamp_utc"])
            else:
                case=cases[cid]
                case.update({k:event[k] for k in ("state","action","timestamp_utc","reason","evidence","outcome")})
                if event["action"]=="Reabrir":
                    case["cycle_started"]=event["timestamp_utc"]
        return cases

    def register(self,category,profile,representation,policy,artist_id,token):
        self._authorize(token)
        if category not in CATEGORIES:
            raise ValueError("Categoría desconocida")
        if profile!=CONTEXT_NONE and profile not in self.engine.profiles:
            raise ValueError("Perfil inválido")
        if representation!=CONTEXT_NONE and representation not in REPRESENTATIONS.values():
            raise ValueError("Representación inválida")
        if policy!=CONTEXT_NONE and policy not in POLICIES:
            raise ValueError("Política inválida")
        if artist_id!=CONTEXT_NONE and artist_id not in set(self.engine.catalog.artist_mbid.astype(str)):
            raise ValueError("Artista desconocido")
        priority=CATEGORIES[category]
        state="Escalado" if priority in ("Alta","Crítica") else "Pendiente"
        with self.lock:
            rows=self._read()
            cid="SB-"+uuid.uuid4().hex
            self._append(rows,dict(case_id=cid,action="Registrar",category=category,
                priority=priority,state=state,profile=profile,representation=representation,
                policy=policy,artist_mbid=artist_id,reason="Registro estructurado local",
                evidence="",outcome=""))
        return cid

    def transition(self,cid,action,reason,evidence,outcome,token):
        self._authorize(token)
        reason=clean_reason(reason)
        if evidence not in EVIDENCE:
            raise ValueError("Selecciona una fuente de evidencia")
        if action=="Resolver":
            if outcome not in OUTCOMES:
                raise ValueError("La resolución necesita una decisión explícita")
        elif outcome not in ("",None):
            raise ValueError("El resultado solo corresponde a una resolución")
        with self.lock:
            rows=self._read()
            case=self._cases(rows).get(cid)
            if case is None:
                raise ValueError("Expediente desconocido")
            state=next_state(case["state"],action,case["priority"])
            self._append(rows,dict(case_id=cid,action=action,state=state,
                                  reason=reason,evidence=evidence,outcome=outcome or ""))
        return state

    def history(self,token,cid=None):
        self._authorize(token)
        with self.lock:
            rows=self._read()
            if cid is not None and cid not in self._cases(rows):
                raise ValueError("Expediente desconocido")
            return [r for r in rows if cid is None or r["case_id"]==cid]

    def cases(self,token):
        self._authorize(token)
        with self.lock:
            cases=self._cases(self._read())
            result=[]
            for case in cases.values():
                deadline=datetime.fromisoformat(case["cycle_started"])+timedelta(hours=TARGET_HOURS[case["priority"]])
                result.append(dict(case,owner=ROLES[case["state"]],target_utc=deadline.isoformat(),
                                   overdue=case["state"]!="Resuelto" and utc_now()>deadline))
            return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",required=True)
    parser.parse_args()
    # No leer ni crear expedientes reales. Ejercicio aislado y sintético.
    token=secrets.token_hex(24)
    with tempfile.TemporaryDirectory() as folder:
        store=ComplaintStore(SideBEngine(ROOT,review_token=token),Path(folder)/"synthetic.json")
        ordinary=store.register("Género musical incorrecto","rock","artist_only",
                                list(POLICIES)[0],CONTEXT_NONE,token)
        severe=store.register("Exposición de información privada",CONTEXT_NONE,
                              CONTEXT_NONE,CONTEXT_NONE,CONTEXT_NONE,token)
        if [c["state"] for c in store.cases(token)]!=["Pendiente","Escalado"]:
            raise ValueError("Clasificación incorrecta")
        store.transition(ordinary,"Iniciar revisión","Revisión sintética del catálogo",EVIDENCE[0],"",token)
        store.transition(ordinary,"Resolver","Resolución sintética de prueba",EVIDENCE[0],OUTCOMES[0],token)
        store.transition(ordinary,"Reabrir","Reconsideración sintética de prueba",EVIDENCE[0],"",token)
        store.transition(severe,"Resolver","Contención sintética de prueba",EVIDENCE[-1],OUTCOMES[-1],token)
        if len(store.history(token))!=6 or [c["state"] for c in store.cases(token)]!=["Reabierto","Resuelto"]:
            raise ValueError("Ciclo de reclamación incorrecto")
    print("2 expedientes SINTÉTICOS; 6 eventos firmados; escalamiento y reapertura verificados.")
    print("No se consultaron expedientes reales ni se modificaron rankings.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
