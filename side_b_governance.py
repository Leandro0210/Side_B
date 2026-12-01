"""Gobernanza y procedencia: valida registro local, no concede permisos."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from datetime import date
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
REGISTER = "docs/gobernanza/registro_v017.json"
DATASET = "data/dataset_v1/side_b_dataset.csv"
ARTISTS = "data/dataset_v1/artists.csv"
ROLES = ("developer","owner","auditor","affected","providers")
STAKEHOLDERS = {"oyentes","artistas_bajo","artistas_medio","artistas_alto","proveedores",
                "desarrollador","responsable","auditor","docente"}
EXPECTED_SOURCES = {
    "MB_LICENSE": "https://musicbrainz.org/doc/About/Data_License",
    "MB_DATABASE": "https://musicbrainz.org/doc/MusicBrainz_Database",
    "MB_API": "https://musicbrainz.org/doc/MusicBrainz_API",
    "MB_RATE": "https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting",
    "LB_ABOUT": "https://listenbrainz.org/about/",
    "LB_POPULARITY": "https://listenbrainz.readthedocs.io/en/latest/users/api/popularity.html",
    "LB_API": "https://listenbrainz.readthedocs.io/en/latest/users/api/index.html",
    "LB_TERMS": "https://listenbrainz.org/terms-of-service/",
    "MB_PRIVACY": "https://metabrainz.org/gdpr"
}
EXPECTED_FIELDS = {
    "mb_core": {"recording_mbid","track_name","duration_ms","recording_disambiguation",
                "artist_mbid","artist_name","artist_country","artist_type"},
    "mb_genres": {"recording_genres","artist_genres"},
    "lb_counts": {"recording_listens","recording_listeners","artist_listens","artist_listeners"},
    "derived_genre": {"effective_genres","genre_source"},
    "sampling": {"recording_browse_offset","sampling_genre","artist_search_rank","artist_search_offset"},
    "derived_status": {"quality_flags","recording_popularity_status","artist_popularity_status",
                       "artist_popularity_group","extracted_at","musicbrainz_url","data_sources"},
}


def read_header(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return next(csv.reader(f))


def load(root=ROOT):
    return json.loads((Path(root)/REGISTER).read_text(encoding="utf-8"))


def validate(record,root=ROOT):
    root=Path(root)
    if record["schema_version"]!=1 or any(record[k] is not False for k in
            ("participation_verified","commercial_authorized","public_deployment_authorized","legal_clearance")):
        raise ValueError("El registro no puede acreditar autorizaciones inexistentes")
    reviewed=date.fromisoformat(record["reviewed_on"])
    manifest=json.loads((root/"data/dataset_v1/manifest.json").read_text(encoding="utf-8-sig"))
    if record["collection_date"]!=manifest["collected_at_utc"][:10] or reviewed<date.fromisoformat(record["collection_date"]):
        raise ValueError("Fecha de procedencia incoherente")
    stakeholders=record["stakeholders"]
    if len(stakeholders)!=len(STAKEHOLDERS) or {r["id"] for r in stakeholders}!=STAKEHOLDERS:
        raise ValueError("Stakeholders incompletos o duplicados")
    if any(not str(r[k]).strip() for r in stakeholders for k in ("name","interest","risk","participation","evidence")):
        raise ValueError("Stakeholder sin evidencia o mecanismo de consulta")
    activities=record["raci"]
    if len(activities)!=7 or len({r["activity"] for r in activities})!=7:
        raise ValueError("Actividades RACI incompletas")
    for row in activities:
        values=[row[k] for k in ROLES]
        if set(values)-set("RACI") or values.count("A")!=1 or "R" not in values or row["owner"]!="A":
            raise ValueError("RACI exige una aprobación y ejecución asignada")
    sources=record["sources"]
    if len(sources)!=len(EXPECTED_SOURCES) or {r["id"]:r["url"] for r in sources}!=EXPECTED_SOURCES:
        raise ValueError("Referencias oficiales incompletas")
    if any(urlparse(r["url"]).scheme!="https" or r["reviewed_on"]!=record["reviewed_on"] for r in sources):
        raise ValueError("Referencia no verificable")
    if next(r for r in sources if r["id"]=="LB_TERMS")["status"]!="acceso_parcial_javascript":
        raise ValueError("No declarar revisión completa de términos inaccesibles")
    groups=record["field_groups"]
    if len(groups)!=len(EXPECTED_FIELDS) or {g["id"]:set(g["fields"]) for g in groups}!=EXPECTED_FIELDS:
        raise ValueError("Clasificación de columnas incoherente")
    fields=[f for g in groups for f in g["fields"]]
    header=read_header(root/DATASET)
    if len(fields)!=len(set(fields)) or set(fields)!=set(header) or len(fields)!=len(header):
        raise ValueError("Inventario no cubre las columnas reales")
    if not set(read_header(root/ARTISTS))<=set(fields):
        raise ValueError("Campos de artistas sin clasificación")
    for g in groups:
        if not g["conditions"] or not g["license"] or not g["refs"] or not set(g["refs"])<=set(EXPECTED_SOURCES):
            raise ValueError("Grupo de datos sin condiciones o fuentes")
    by_id={g["id"]:g for g in groups}
    if not by_id["mb_genres"]["license"].startswith("CC BY-NC-SA 3.0") or "no confirmado" not in by_id["lb_counts"]["license"]:
        raise ValueError("No sustituir licencias de origen ni afirmar permiso de agregados")
    controls={r["id"]:r for r in record["controls"]}
    expected={"MB_API":"control_existente","LB_API":"control_prospectivo","HUMAN":"no_autorizado",
              "REUSE":"revision_pendiente","HISTORY":"revision_pendiente"}
    if len(record["controls"])!=len(expected) or {k:v["state"] for k,v in controls.items()}!=expected:
        raise ValueError("Controles pendientes o límites no pueden cerrarse automáticamente")
    return {"stakeholders":len(stakeholders),"activities":len(activities),"columns":len(fields),
            "groups":len(groups),"sources":len(sources),"controls":len(controls)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",required=True)
    parser.parse_args()
    stats=validate(load())
    print("Gobernanza: "+", ".join(f"{v} {k}" for k,v in stats.items()))
    print("Validación estructural; sin autorización comercial, despliegue público ni dictamen jurídico.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
