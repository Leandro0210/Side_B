"""Traza verificable del cupo: mismo perfil, representación, candidatos y puntuación."""
from __future__ import annotations

import argparse
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

from side_b_dashboard_core import SideBEngine, POLICIES, REPRESENTATIONS, GROUPS
from side_b_weighted_exposure import ROOT, SOURCE, read_rows

PAIRS = {"AB": tuple(list(POLICIES)[:2]), "CD": tuple(list(POLICIES)[2:])}
MODE_CSV = {"with_sampling": "original_con_muestreo", "artist_only": "solo_etiquetas_artista"}
SORT_COLUMNS = ["ranking_score", "content_similarity", "artist_mbid"]


def trace_pool(pool, k):
    """Reconstruye ambas fases del greedy histórico; no modifica ni reemplaza el motor."""
    if isinstance(k, bool) or not isinstance(k, int) or not 1 <= k <= 30:
        raise ValueError("K debe ser un entero entre 1 y 30")
    if pool.artist_mbid.duplicated().any() or not set(pool.pop_group).issubset(GROUPS):
        raise ValueError("Candidatos duplicados o terciles inválidos")
    base = pool.sort_values(SORT_COLUMNS, ascending=[False,False,True], kind="mergesort")
    cap = math.ceil(k / len(GROUPS))
    chosen, events, counts = [], {}, Counter()
    for i, r in enumerate(base.itertuples(index=False), 1):
        aid = str(r.artist_mbid)
        before = counts[r.pop_group]
        if len(chosen) >= k:
            first = "no_evaluado_lista_completa"
            before = None
        elif before >= cap:
            first = "omitido_por_cupo"
        else:
            first = "seleccionado"
            chosen.append(aid)
            counts[r.pop_group] += 1
        events[aid] = dict(score_rank=i, first_pass=first, group_count_before=before,
                           second_pass="no_necesaria", relaxation_count_before=None)
    first_n = len(chosen)
    target = min(k,len(base))
    relaxed = first_n < target
    if relaxed:
        for r in base.itertuples(index=False):
            aid = str(r.artist_mbid)
            event = events[aid]
            if event["first_pass"] == "seleccionado":
                event["second_pass"] = "ya_seleccionado"
            elif len(chosen) >= target:
                event["second_pass"] = "no_evaluado_lista_completa"
            else:
                event["relaxation_count_before"] = counts[r.pop_group]
                event["second_pass"] = "recuperado"
                chosen.append(aid)
                counts[r.pop_group] += 1
    return events, chosen, relaxed, cap, first_n


def compare(engine, profile, representation, pair, k=10):
    """Compara políticas de igual peso, sin decisiones locales de supervisión."""
    if pair not in PAIRS:
        raise ValueError("Comparar únicamente A/B o C/D")
    if isinstance(k,bool) or not isinstance(k,int) or not 1<=k<=30:
        raise ValueError("K debe ser un entero entre 1 y 30")
    left, right = PAIRS[pair]
    weight, _ = POLICIES[left]
    if POLICIES[right] != (weight,True) or POLICIES[left][1]:
        raise ValueError("Las políticas no aíslan el efecto del cupo")
    a, pool_a, _ = engine.recommendations(profile,left,representation,k,False)
    b, pool_b, engine_relaxed = engine.recommendations(profile,right,representation,k,False)
    if not pool_a.equals(pool_b):
        raise ValueError("Los conjuntos de candidatos o puntuaciones difieren")
    if pool_a.empty:
        pool_a = pool_a.assign(ranking_score=[])
    events, chosen, relaxed, cap, first_n = trace_pool(pool_a,k)
    ids_a = a.artist_mbid.astype(str).tolist() if not a.empty else []
    ids_b = b.artist_mbid.astype(str).tolist() if not b.empty else []
    base_ids = sorted(events,key=lambda x:events[x]["score_rank"])
    if ids_a != base_ids[:k] or ids_b != chosen or relaxed != engine_relaxed:
        raise ValueError("La traza no reproduce el motor original")
    pos_a = {aid:i for i,aid in enumerate(ids_a,1)}
    pos_b = {aid:i for i,aid in enumerate(ids_b,1)}
    scored = {str(r.artist_mbid):r for r in pool_a.itertuples(index=False)}
    rows = []
    for artist in engine.catalog.sort_values("artist_mbid").itertuples(index=False):
        aid = str(artist.artist_mbid)
        p, q = pos_a.get(aid), pos_b.get(aid)
        eligible = aid in scored
        if not eligible:
            effect = "no_elegible"
        elif p is None and q is None:
            effect = "fuera_de_ambos"
        elif p is None:
            effect = "incorporado"
        elif q is None:
            effect = "excluido"
        elif p == q:
            effect = "sin_cambio"
        elif q < p:
            effect = "asciende"
        else:
            effect = "desciende"
        event = events.get(aid,dict(score_rank=None,first_pass="no_elegible",
                    group_count_before=None,second_pass="no_elegible",relaxation_count_before=None))
        r = scored.get(aid)
        rows.append(dict(profile=profile, representation=representation,pair=pair,k=k,
                         artist_mbid=aid,artist_name=str(artist.artist_name),group=str(artist.pop_group),
                         eligible=eligible,similarity=float(r.content_similarity) if eligible else None,
                         popularity_percentile=float(artist.pop_percentile),
                         score=float(r.ranking_score) if eligible else None,position_without=p,
                         position_with=q,effect=effect,initial_cap=cap,
                         relaxed=relaxed,**event))
    meta = dict(profile=profile,representation=representation,pair=pair,k=k,weight=weight,
                eligible_total=len(pool_a),target=min(k,len(pool_a)),first_pass_selected=first_n,
                initial_cap=cap,relaxed=relaxed,
                recovered=sum(r["second_pass"]=="recuperado" for r in rows))
    return rows,meta


def explain(row,meta):
    """Texto derivado de la traza; distingue decisión individual de relajación global."""
    if not row["eligible"]:
        return "No elegible: la similitud textual con el perfil no es positiva en esta representación. No se aplicó el cupo."
    first = row["first_pass"]
    before = row["group_count_before"]
    cap = row["initial_cap"]
    if first=="omitido_por_cupo":
        reason = f"Primera pasada: el tercil ya tenía {before}/{cap} artistas; se omitió por cupo."
    elif first=="seleccionado":
        reason = f"Primera pasada: había {before}/{cap} artistas de su tercil; fue seleccionado."
    else:
        reason = "Primera pasada: no se evaluó porque el Top-K ya estaba completo."
    if row["second_pass"]=="recuperado":
        reason += (f" Recuperado en segunda pasada: había {row['relaxation_count_before']} artistas "
                   "de su tercil y se completó la lista sin respetar el límite inicial.")
    elif row["effect"]=="excluido":
        reason += " Quedó fuera de la lista con cupo."
    elif row["effect"]=="fuera_de_ambos":
        reason += " Tampoco alcanzó el Top-K por puntuación sin cupo."
    if meta["relaxed"]:
        reason += (f" Relajación global: la primera pasada seleccionó {meta['first_pass_selected']} "
                   f"de {meta['target']} puestos posibles; se recuperaron {meta['recovered']}.")
    return reason


def audit(engine, root=ROOT):
    """24 comparaciones y cotejo de las 476 posiciones de los rankings históricos."""
    historical=defaultdict(list)
    for row in read_rows(Path(root)/SOURCE):
        historical[row["representation"],row["profile"],row["policy"][0]].append(row)
    expected={(rep,profile,p) for rep in MODE_CSV.values() for profile in engine.profiles for p in "ABCD"}
    if set(historical)!=expected or sum(map(len,historical.values()))!=476:
        raise ValueError("Fuente histórica incompleta")
    all_rows, summaries = [], []
    positions=0
    for rep in REPRESENTATIONS.values():
        for profile in sorted(engine.profiles):
            for pair in PAIRS:
                rows, meta=compare(engine,profile,rep,pair,10)
                for p,field in zip(pair,("position_without","position_with")):
                    actual=sorted((r[field],r["artist_mbid"],r["group"],r["score"]) for r in rows if r[field] is not None)
                    saved=sorted((int(r["position"]),r["artist_mbid"],r["group"],float(r["ranking_score"]))
                                 for r in historical[MODE_CSV[rep],profile,p])
                    if len(actual)!=len(saved) or any(a[:3]!=b[:3] or not math.isclose(a[3],b[3],abs_tol=1e-6,rel_tol=0)
                                                   for a,b in zip(actual,saved)):
                        raise ValueError("La traza no coincide con el ranking histórico")
                    positions+=len(actual)
                counts=Counter(r["effect"] for r in rows)
                summary=dict(**meta,**{name:counts[name] for name in
                             ("incorporado","excluido","asciende","desciende","sin_cambio","fuera_de_ambos","no_elegible")})
                summaries.append(summary)
                all_rows.extend(rows)
    if positions!=476 or len(summaries)!=24:
        raise ValueError("Cobertura de auditoría incompleta")
    return all_rows,summaries


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",required=True)
    parser.add_argument("--out",type=Path,help="Directorio externo para exportar trazas reproducibles")
    args=parser.parse_args()
    rows,summaries=audit(SideBEngine(ROOT,review_token=""))
    totals=Counter(r["effect"] for r in rows)
    if (totals["incorporado"],totals["excluido"],totals["asciende"]+totals["desciende"])!=(36,36,42):
        raise ValueError("Cambios históricos inesperados")
    if args.out:
        destination=args.out.resolve()
        if destination.is_relative_to(ROOT.resolve()):
            raise ValueError("Exportar fuera del repositorio para preservar las evidencias")
        destination.mkdir(parents=True,exist_ok=True)
        for name,table in (("cap_trace.csv",rows),("cap_summary.csv",summaries)):
            with (destination/name).open("w",encoding="utf-8",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=list(table[0]))
                writer.writeheader()
                writer.writerows(table)
    print(f"24 comparaciones, 476 posiciones, {len(rows)} trazas individuales.")
    print(f"Inclusiones: {totals['incorporado']}; exclusiones: {totals['excluido']}; "
          f"cambios de puesto: {totals['asciende']+totals['desciende']}.")
    print(f"Comparaciones con relajación: {sum(r['relaxed'] for r in summaries)}; "
          f"recuperaciones: {sum(r['recovered'] for r in summaries)}.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
