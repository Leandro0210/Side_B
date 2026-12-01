"""Comparación descriptiva multicriterio SIDE B; sin puntuación ética global."""
from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from collections import defaultdict

from side_b_weighted_exposure import (
    ROOT, SOURCE, REPRESENTATIONS, POLICIES, read_rows,
    calculate as calculate_exposure, check_exports as check_exposure,
)
from side_b_distributive_distance import (
    calculate as calculate_distance, check_exports as check_distance,
)

OUTPUT = "data/comparacion_etica_v015/policy_comparison.csv"
CRITERIA = {
    "similarity_proxy": {
        "label": "Maximizar similitud textual", "direction": 1, "decimals": 6,
        "benefit": "Oyentes: prioriza coincidencia textual con el perfil solicitado.",
        "tradeoff": "Puede favorecer etiquetas más completas; no mide calidad musical ni satisfacción.",
        "review": "Valoraciones consentidas por perfil, cobertura de etiquetas y análisis de errores.",
    },
    "mean_distance": {
        "label": "Proporcionalidad respecto a elegibles", "direction": -1, "decimals": 6,
        "benefit": "Artistas de los tres terciles: busca exposición cercana a la composición elegible.",
        "tradeoff": "La composición elegible puede reproducir sesgos del catálogo; no garantiza igualdad individual.",
        "review": "Revisión de cobertura y elegibilidad, distancia por perfil y acuerdo documentado sobre la referencia.",
    },
    "unique_artists": {
        "label": "Maximizar artistas distintos", "direction": 1, "decimals": 0,
        "benefit": "Oyentes y artistas: amplía la variedad de artistas recomendados entre perfiles.",
        "tradeoff": "No mide diversidad cultural, idiomas ni reparto individual de atención.",
        "review": "Cobertura cultural, repetición por artista y evaluación consentida de descubrimiento.",
    },
    "high_exposure_share": {
        "label": "Reducir exposición ponderada alta", "direction": -1, "decimals": 2,
        "benefit": "Artistas de terciles bajo y medio: desplaza atención hipotética fuera del tercil alto.",
        "tradeoff": "Puede reducir visibilidad de artistas populares; no demuestra beneficios reales ni atención observada.",
        "review": "Exposición por perfil y artista, pertinencia y datos de atención obtenidos con autorización.",
    },
    "low_positions": {
        "label": "Maximizar puestos del tercil bajo", "direction": 1, "decimals": 0,
        "benefit": "Artistas de popularidad baja en la muestra: aumenta oportunidades de aparición.",
        "tradeoff": "No equivale a artistas emergentes; contar puestos ignora posición y calidad.",
        "review": "Exposición ponderada individual, cobertura del catálogo y relevancia evaluada con consentimiento.",
    },
}
GOVERNANCE = (
    "Para la defensa, el autor justifica el criterio y el docente revisa la evidencia; "
    "no se presume aprobación de los afectados. En un uso real, el responsable del sistema "
    "debe decidir y documentar el objetivo, con participación de oyentes y artistas de los tres terciles, "
    "revisión independiente del auditor ético, posibilidad de reclamación y revisión periódica. "
    "Registrar finalidad, representación, métrica, alternativas descartadas, responsables, "
    "evidencia y condiciones de revisión. No activar automáticamente ninguna política ni autorizar despliegue público."
)
NUMERIC = ("similarity_proxy","mean_distance","high_exposure_share")


def winners(rows, criterion):
    if criterion not in CRITERIA or not rows:
        raise ValueError("Criterio desconocido o conjunto vacío")
    direction = CRITERIA[criterion]["direction"]
    best = max(direction*r[criterion] for r in rows)
    return sorted(r["policy"][0] for r in rows
                  if math.isclose(direction*r[criterion],best,rel_tol=0,abs_tol=1e-12))


def dominates(a,b):
    """Mejor o igual en todos los objetivos elegidos y mejor en al menos uno."""
    if a["representation"] != b["representation"]:
        raise ValueError("Comparar únicamente políticas de la misma representación")
    diffs = [m["direction"]*(a[k]-b[k]) for k,m in CRITERIA.items()]
    return all(d>=-1e-12 for d in diffs) and any(d>1e-12 for d in diffs)


def calculate(root: Path = ROOT):
    root = Path(root)
    weighted = calculate_exposure(root)
    distances = calculate_distance(root)
    check_exposure(root,weighted)
    check_distance(root,distances)
    saved = read_rows(root/"data/robustez_v0_2/robustness_overall.csv")
    expected = {(rep,p) for rep in REPRESENTATIONS for p in POLICIES}
    historical = {(r["representation"],r["policy"]):r for r in saved}
    if len(saved)!=8 or set(historical)!=expected:
        raise ValueError("Políticas históricas incompletas")
    ranked = defaultdict(list)
    for row in read_rows(root/SOURCE):
        ranked[row["representation"],row["policy"]].append(row)
    high = {(r["representation"],r["policy"]):r for r in weighted[1] if r["group"]=="high_observed"}
    low = {(r["representation"],r["policy"]):r for r in weighted[1] if r["group"]=="low_observed"}
    distance = {(r["representation"],r["policy"]):r for r in distances[1]}
    rows = []
    for rep,policy in sorted(expected):
        key=rep,policy
        ref=historical[key]
        ranks=ranked[key]
        n=len(ranks)
        unique=len({r["artist_mbid"] for r in ranks})
        sim=float(ref["mean_similarity_proxy"])
        rounded_mean=math.fsum(float(r["content_similarity_proxy"]) for r in ranks)/n
        if (n!=int(ref["total_positions"]) or unique!=int(ref["unique_artists_across_profiles"])
            or low[key]["positions"]!=int(ref["positions_low_observed"])
            or high[key]["positions"]!=int(ref["positions_high_observed"])
            or not 0<=sim<=1 or not math.isclose(sim,rounded_mean,abs_tol=1.5e-6,rel_tol=0)):
            raise ValueError("Métricas históricas incoherentes")
        rows.append(dict(representation=rep,policy=policy,total_positions=n,similarity_proxy=sim,
                         mean_distance=distance[key]["mean_distance"],unique_artists=unique,
                         high_exposure_share=high[key]["exposure_share"],low_positions=low[key]["positions"]))
    for row in rows:
        dominators=[q["policy"][0] for q in rows if q["representation"]==row["representation"]
                    and dominates(q,row)]
        row["dominated_by"]="|".join(sorted(dominators))
        row["pareto_optimal"]="false" if dominators else "true"
    return rows


def export(root, rows):
    path=root/OUTPUT
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k:f"{v:.9f}" if k in NUMERIC else v for k,v in row.items()})


def check_export(root,rows):
    saved=read_rows(root/OUTPUT)
    if len(saved)!=len(rows):
        raise ValueError("Cantidad de filas incorrecta")
    for actual,expected in zip(saved,rows):
        if set(actual)!=set(expected):
            raise ValueError("Columnas de comparación incorrectas")
        for k,v in expected.items():
            if k in NUMERIC:
                if not math.isclose(float(actual[k]),v,rel_tol=0,abs_tol=1e-8):
                    raise ValueError("Métrica no reproducible: "+k)
            elif actual[k]!=str(v):
                raise ValueError("Fila no reproducible: "+k)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write",action="store_true")
    mode.add_argument("--check",action="store_true")
    args=parser.parse_args()
    rows=calculate(ROOT)
    if args.write:
        export(ROOT,rows)
    check_export(ROOT,rows)
    for rep in REPRESENTATIONS:
        subset=[r for r in rows if r["representation"]==rep]
        print(rep)
        for key,criterion in CRITERIA.items():
            print(f"  {criterion['label']}: {', '.join(winners(subset,key))}")
        print("  No dominadas: "+", ".join(r["policy"][0] for r in subset if r["pareto_optimal"]=="true"))
    print("8 políticas-representación, 5 criterios; sin ganador ético universal ni cambio de política.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
