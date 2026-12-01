"""Evaluación residual conservadora; no autoriza cierres ni despliegue."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
import secrets
import tempfile

from side_b_risk_register import ROOT, load_risks, VALID_CHECKS

REGISTER = "docs/gobernanza/riesgos_residuales_v019.json"
EXTRA_CHECKS = {"comparacion_multicriterio","traza_cupos","gobernanza",
                "reclamaciones_sinteticas","calidad_faltantes"}
ALL_CHECKS = set(VALID_CHECKS) | EXTRA_CHECKS
EXPECTED_IDS = {f"R{i:02d}" for i in range(1,12)}


def severity(score):
    return "Alta" if score>=15 else "Media" if score>=8 else "Baja"


def load(root=ROOT):
    return json.loads((Path(root)/REGISTER).read_text(encoding="utf-8"))


def validate(record, root=ROOT):
    root=Path(root)
    if record["schema_version"]!=1 or record["approved"] is not False or record["public_deployment_authorized"] is not False:
        raise ValueError("No se permiten autorizaciones automáticas")
    original={r["id"]:r for r in load_risks(root)}
    rows=record["risks"]
    if len(rows)!=11 or {r["id"] for r in rows}!=EXPECTED_IDS or set(original)!=EXPECTED_IDS:
        raise ValueError("Se requieren los 11 riesgos sin duplicados")
    for r in rows:
        baseline=original[r["id"]]
        p,i=r["initial_probability"],r["initial_impact"]
        rp,ri=r["residual_probability"],r["residual_impact"]
        if any(type(x) is not int or not 1<=x<=5 for x in (p,i,rp,ri)):
            raise ValueError("Escala cualitativa inválida")
        if (p,i)!=(baseline["probabilidad_1_5"],baseline["impacto_1_5"]):
            raise ValueError("No alterar la referencia inicial")
        if (rp,ri)!=(p,i) or r["residual_priority"]!=rp*ri or r["estimate_status"]!="PROVISIONAL_SIN_REESTIMACION":
            raise ValueError("No reestimar sin evidencia de reducción")
        if r["decision"]!="PENDIENTE_REVISION_HUMANA" or r["owner"]!=baseline["responsable_rol"]:
            raise ValueError("Decisión o responsable incoherente")
        if any(not str(r[k]).strip() for k in ("justification","mitigations","approval_role","review_role")):
            raise ValueError("Falta justificación o rol")
        checks=r["technical_checks"]
        if not checks or len(set(checks))!=len(checks) or not set(checks)<=ALL_CHECKS:
            raise ValueError("Control técnico desconocido o duplicado")
        if not set(filter(None,baseline["verificaciones"].split("|")))<=set(checks):
            raise ValueError("No omitir controles históricos")
        if not r["evidence"]:
            raise ValueError("Falta evidencia")
        for path in r["evidence"]:
            pth=Path(path)
            if pth.is_absolute() or ".." in pth.parts or not (root/pth).is_file() or path.startswith("data/supervision/"):
                raise ValueError("Ruta de evidencia inválida o privada")
        gates=r["closure_criteria"]
        if len(gates)!=2 or {g["id"] for g in gates}!={r["id"]+"-C01",r["id"]+"-C02"}:
            raise ValueError("Criterios incompletos")
        for g in gates:
            if g["status"]!="PENDIENTE" or g["verified"] is not False:
                raise ValueError("No cerrar criterios sin revisión humana")
            if not g["criterion"].strip() or not g["required_evidence"].strip():
                raise ValueError("Criterio sin evidencia exigida")
    return rows


def _quality(root):
    import pandas as pd
    df=pd.read_csv(root/"data/dataset_v1/side_b_dataset.csv",dtype=str,keep_default_na=False)
    quality=json.loads((root/"data/dataset_v1/quality_report.json").read_text(encoding="utf-8-sig"))
    for col,key in (("recording_genres","missing_recording_genres"),
                    ("recording_listeners","missing_recording_listeners"),
                    ("duration_ms","missing_duration")):
        if int(df[col].str.strip().eq("").sum())!=quality[key]:
            raise ValueError("Faltantes no coinciden con reporte histórico")
    artists=df.drop_duplicates("artist_mbid")
    countries=dict(Counter(artists.artist_country))
    if len(df)!=576 or len(artists)!=72 or countries!=quality["artist_countries"]:
        raise ValueError("Cobertura no coincide con reporte")
    return "Faltantes y países cotejados con los datos; no acredita representatividad."


def _multicriteria(root):
    from side_b_policy_comparison import calculate, check_export
    check_export(root,calculate(root))
    return "Cinco criterios y ambas representaciones reproducidos."


def _caps(root):
    from side_b_dashboard_core import SideBEngine
    from side_b_cap_explanation import audit
    rows,summary=audit(SideBEngine(root,review_token=""),root)
    if len(rows)!=1728 or len(summary)!=24:
        raise ValueError("Cobertura de trazas incompleta")
    return "24 comparaciones y 476 puestos cotejados; no acredita comprensión humana."


def _governance(root):
    from side_b_governance import load as load_governance, validate as validate_governance
    validate_governance(load_governance(root),root)
    return "Registro, fuentes y RACI validados estructuralmente; permisos externos pendientes."


def _complaints(root):
    from side_b_dashboard_core import SideBEngine
    from side_b_complaints import ComplaintStore, CONTEXT_NONE, EVIDENCE, OUTCOMES
    token=secrets.token_hex(24)
    with tempfile.TemporaryDirectory() as directory:
        store=ComplaintStore(SideBEngine(root,review_token=token),Path(directory)/"synthetic.json")
        cid=store.register("Exposición de información privada",CONTEXT_NONE,CONTEXT_NONE,CONTEXT_NONE,CONTEXT_NONE,token)
        if store.cases(token)[0]["state"]!="Escalado":
            raise ValueError("Escalamiento incorrecto")
        before=store.path.read_bytes()
        try:
            store.transition(cid,"Resolver","Resolución sintética verificable",EVIDENCE[-1],OUTCOMES[-1],"incorrecta")
        except PermissionError:
            pass
        else:
            raise ValueError("Acción sin autorización")
        if store.path.read_bytes()!=before:
            raise ValueError("Acción rechazada modificó expediente")
        store.transition(cid,"Resolver","Resolución sintética verificable",EVIDENCE[-1],OUTCOMES[-1],token)
        store.transition(cid,"Reabrir","Reapertura sintética verificable",EVIDENCE[-1],"",token)
        store.transition(cid,"Escalar","Escalamiento sintético verificable",EVIDENCE[-1],"",token)
        if len(store.history(token,cid))!=4:
            raise ValueError("Historial sintético incompleto")
    return "Ciclo sintético y autorización; no se consultaron casos reales."


def technical_checks(root=ROOT):
    from validar_integral_side_b import run_audit
    root=Path(root)
    result=list(run_audit(root)["checks"])
    for name,fn in (("calidad_faltantes",_quality),("comparacion_multicriterio",_multicriteria),
                    ("traza_cupos",_caps),("gobernanza",_governance),("reclamaciones_sinteticas",_complaints)):
        try:
            result.append({"id":name,"status":"OK","detail":fn(root)})
        except (ValueError,AssertionError,OSError,KeyError,TypeError,RuntimeError) as exc:
            result.append({"id":name,"status":"FALLA","detail":type(exc).__name__})
    return result


def evaluate(root=ROOT, checks=None):
    rows=validate(load(root),root)
    checks=technical_checks(root) if checks is None else checks
    statuses={}
    for c in checks:
        if c["id"] not in ALL_CHECKS or c["id"] in statuses or c["status"] not in ("OK","PENDIENTE","FALLA"):
            raise ValueError("Diagnóstico de controles inválido")
        statuses[c["id"]]=c["status"]
    result=[]
    for r in rows:
        controls=[{"id":k,"status":statuses.get(k,"PENDIENTE")} for k in r["technical_checks"]]
        found={c["status"] for c in controls}
        state="FALLA" if "FALLA" in found else "PARCIAL" if "OK" in found else "PENDIENTE"
        result.append(dict(r,control_status=state,controls=controls,
                           residual_severity=severity(r["residual_priority"]),closed=False))
    summary={"total":len(result),"high":sum(r["residual_priority"]>=15 for r in result),
             "closed":0,"pending_criteria":sum(len(r["closure_criteria"]) for r in result),
             "failed_controls":sum(c=="FALLA" for c in statuses.values()),
             "pending_controls":sum(c=="PENDIENTE" for c in statuses.values())+len(ALL_CHECKS-set(statuses))}
    return {"risks":result,"summary":summary,"public_deployment_authorized":False,
            "note":"Referencia conservadora provisional; reducción no cuantificada. Revisión humana pendiente."}


def markdown(report):
    s=report["summary"]
    lines=["### Riesgo residual — diagnóstico",f"**{s['total']} riesgos abiertos · {s['high']} de prioridad alta provisional · {s['pending_criteria']} criterios pendientes.**",
           f"Controles fallidos: {s['failed_controls']}; pendientes: {s['pending_controls']}.",
           "**Despliegue público NO autorizado.** "+report["note"],"",
           "| ID | Inicial | Residual provisional | Control | Decisión |","|---|---:|---:|---|---|"]
    for r in report["risks"]:
        lines.append(f"| {r['id']} | {r['initial_probability']*r['initial_impact']}/25 | {r['residual_priority']}/25 | {r['control_status']} | Pendiente |")
    return "\n".join(lines)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",required=True)
    parser.add_argument("--out",type=Path,help="Directorio externo opcional")
    args=parser.parse_args()
    report=evaluate()
    print(markdown(report))
    if args.out:
        out=args.out.resolve()
        if out.is_relative_to(ROOT.resolve()):
            raise ValueError("Exportar fuera del repositorio")
        out.mkdir(parents=True,exist_ok=True)
        (out/"riesgos_residuales_v019.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        (out/"riesgos_residuales_v019.md").write_text(markdown(report)+"\n",encoding="utf-8")
    return int(report["summary"]["failed_controls"]>0)


if __name__=="__main__":
    raise SystemExit(main())
