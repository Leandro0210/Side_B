"""Reconstrucción independiente del ranking histórico, con biblioteca estándar.

El motor se importa exclusivamente para el cotejo posterior, nunca para reconstruir.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
DATASET = "data/dataset_v1/side_b_dataset.csv"
RANKS = "data/robustez_v0_2/robustness_recommendations.csv"
DETAIL = "data/robustez_v0_2/robustness_by_profile.csv"
# Git blob IDs de master afa15fa (incluyen BOM y finales de línea históricos).
BASELINE = {
    DATASET: "6e400be2c9720c3410a586c4ba7e1ca22e5125c4",
    RANKS: "2bfce281e28980352ef3fc0b059eaf3ab9c35395",
    DETAIL: "27a5c67f4c76edbdc6da62573e3f01e2ca6d5adc",
}
HIST_TOL = 0.5e-6 + 1e-11
ENGINE_TOL = 2e-12
GROUPS = ("low_observed","medium_observed","high_observed")
PROFILES = ("electronic","hip hop","indie rock","latin","pop","rock")
MODES = {"original_con_muestreo":"with_sampling","solo_etiquetas_artista":"artist_only"}
POLICIES = {"A_pop25_sin_tope":(.25,False),"B_pop25_con_tope":(.25,True),
            "C_pop05_sin_tope":(.05,False),"D_pop05_con_tope":(.05,True)}
KEYS = {(m,p,policy) for m in MODES for p in PROFILES for policy in POLICIES}


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames):
            raise ValueError("Cabecera CSV inválida")
        rows=list(reader)
    if not rows or any(None in row or None in row.values() for row in rows):
        raise ValueError("CSV vacío o filas incompletas")
    return rows


def git_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data,
                        usedforsecurity=False).hexdigest()


def check_integrity(root):
    return [{"path":path,"expected":expected,"actual":git_blob((Path(root)/path).read_bytes())}
            for path,expected in BASELINE.items()]


def token(raw):
    value=re.sub(r"[^\w]+","_",str(raw).casefold().strip(),flags=re.UNICODE).strip("_")
    return "g_"+value if value else ""


def percentiles(values):
    """Rango promedio para empates, dividido entre N (no min-max)."""
    if not values or any(not math.isfinite(v) or v<0 for v in values):
        raise ValueError("Popularidad comparable requerida")
    counts=Counter(values)
    start=0
    by_value={}
    for value,n in sorted(counts.items()):
        by_value[value]=(start+(n+1)/2)/len(values)
        start+=n
    return [by_value[v] for v in values]


def catalog_from_rows(tracks):
    """Selecciona la fila histórica ilustrativa por reglas, sin motor ni pandas."""
    if len({r["recording_mbid"] for r in tracks})!=len(tracks):
        raise ValueError("Grabaciones duplicadas")
    if any(not r["artist_mbid"].strip() or not r["recording_mbid"].strip() for r in tracks):
        raise ValueError("Identificador vacío")
    ordered=sorted(tracks,key=lambda r:(r["artist_mbid"],-bool(r["recording_genres"].strip()),
                                        -bool(r["duration_ms"].strip()),r["recording_mbid"]))
    chosen={}
    for r in ordered:
        chosen.setdefault(r["artist_mbid"],r)
    result=[]
    for r in chosen.values():
        try:
            listeners=float(r["artist_listeners"])
        except ValueError:
            continue
        if not math.isfinite(listeners) or listeners<0 or r["artist_popularity_group"].strip() not in GROUPS:
            continue
        result.append(dict(r,group=r["artist_popularity_group"].strip(),listeners=int(listeners)))
    if len(result)<3:
        raise ValueError("Menos de tres artistas comparables")
    for row,p in zip(result,percentiles([r["listeners"] for r in result])):
        row["percentile"]=p
    return result


def tags(row,mode):
    if mode not in MODES:
        raise ValueError("Representación desconocida")
    values=set(token(t) for t in row["artist_genres"].split(";") if t.strip())
    if mode=="original_con_muestreo":
        values.add(token(row["sampling_genre"]))
    return sorted(t for t in values if t)


def normalized_vectors(documents):
    """TF-IDF suavizado con frecuencia real, normalización L2, vocabulario local."""
    df=Counter(t for doc in documents for t in set(doc))
    n=len(documents)
    idf={t:math.log((1+n)/(1+f))+1 for t,f in df.items()}
    vectors=[]
    for doc in documents:
        vector={t:freq*idf[t] for t,freq in Counter(doc).items()}
        norm=math.sqrt(math.fsum(v*v for v in vector.values()))
        vectors.append({t:v/norm for t,v in vector.items()} if norm else {})
    return vectors,idf


def similarity(vector,query,idf):
    # Consulta de una sola etiqueta: vector unitario en esa dimensión.
    if query not in idf:
        return 0.0
    return round(vector.get(query,0.0),12)


def order_candidates(pool,weight):
    scored=[dict(r,score=(1-weight)*r["similarity"]+weight*r["percentile"])
            for r in pool if r["similarity"]>0]
    return sorted(scored,key=lambda r:(-r["score"],-r["similarity"],r["artist_mbid"]))


def select(ordered,k,capped):
    """Primera pasada con límite; recuperación por orden base sin reordenar."""
    if type(k) is not int or k<1:
        raise ValueError("K inválido")
    if not capped:
        return ordered[:k],False
    limit=math.ceil(k/len(GROUPS))
    counts=Counter()
    selected=[]
    for r in ordered:
        if len(selected)==k:
            break
        if counts[r["group"]]<limit:
            selected.append(r)
            counts[r["group"]]+=1
    relaxed=len(selected)<min(k,len(ordered))
    if relaxed:
        already={r["artist_mbid"] for r in selected}
        selected.extend([r for r in ordered if r["artist_mbid"] not in already][:k-len(selected)])
    return selected,relaxed


def reconstruct(root=ROOT):
    tracks=read_csv(Path(root)/DATASET)
    catalog=catalog_from_rows(tracks)
    if len(tracks)!=576 or len(catalog)!=72 or set(r["sampling_genre"] for r in catalog)!=set(PROFILES):
        raise ValueError("El catálogo no coincide con el alcance experimental")
    scenarios={}
    for mode in MODES:
        vectors,idf=normalized_vectors([tags(r,mode) for r in catalog])
        for profile in PROFILES:
            q=token(profile)
            pool=[dict(r,similarity=similarity(vec,q,idf)) for r,vec in zip(catalog,vectors)]
            for policy,(weight,capped) in POLICIES.items():
                ordered=order_candidates(pool,weight)
                ranked,relaxed=select(ordered,10,capped)
                scenarios[mode,profile,policy]={"pool":ordered,"ranked":ranked,"relaxed":relaxed}
    return scenarios


def key(row):
    return tuple(row[k] for k in ("representation","profile","policy"))


def index_reference(rows,position=False):
    result={}
    for r in rows:
        k=key(r)
        if k not in KEYS:
            raise ValueError("Escenario histórico desconocido")
        if position:
            k=(*k,int(r["position"]))
            if not 1<=k[-1]<=10:
                raise ValueError("Posición histórica inválida")
        if k in result:
            raise ValueError("Clave histórica duplicada")
        result[k]=r
    return result


def compare_history(scenarios,rank_rows,detail_rows):
    """Discrepancias por campo y contexto; tolerancia solo para números redondeados."""
    rank_index=index_reference(rank_rows,True)
    detail_index=index_reference(detail_rows)
    errors=[]
    positions=[]
    summaries=[]
    actual_keys=set()
    max_sim=max_score=0.0
    def eq(context,field,expected,actual):
        if expected!=actual:
            errors.append(dict(context=context,field=field,expected=expected,actual=actual))
    def numeric(context,field,expected,actual):
        try:
            e=float(expected)
            delta=abs(e-actual)
        except (ValueError,TypeError):
            delta=math.inf
        if not math.isfinite(delta) or delta>HIST_TOL:
            errors.append(dict(context=context,field=field,expected=expected,actual=actual))
        return delta if math.isfinite(delta) else None
    eq("cobertura","escenarios",48,len(scenarios))
    eq("cobertura","referencias de posiciones",476,len(rank_index))
    eq("cobertura","referencias de escenarios",48,len(detail_index))
    for k,case in scenarios.items():
        context="/".join(k)
        start=len(errors)
        pool,ranked=case["pool"],case["ranked"]
        h=detail_index.get(k)
        if h is None:
            eq(context,"escenario histórico","presente","ausente")
        else:
            eq(context,"eligible_total",int(h["eligible_total"]),len(pool))
            eq(context,"recommended_n",int(h["recommended_n"]),len(ranked))
            eq(context,"cap_relaxed",h["cap_relaxed"].lower(),str(case["relaxed"]).lower())
            numeric(context,"mean_similarity_proxy",h["mean_similarity_proxy"],
                    math.fsum(r["similarity"] for r in ranked)/len(ranked))
            total_weight=math.fsum(1/math.log2(j+2) for j in range(len(ranked)))
            for g in GROUPS:
                eligible=sum(r["group"]==g for r in pool)
                selected=sum(r["group"]==g for r in ranked)
                eq(context,"eligible_"+g,int(h["eligible_"+g]),eligible)
                eq(context,"topk_"+g,int(h["topk_"+g]),selected)
                numeric(context,"eligible_share_"+g,h["eligible_share_"+g],eligible/len(pool))
                numeric(context,"topk_share_"+g,h["topk_share_"+g],selected/len(ranked))
                exposure=math.fsum(1/math.log2(j+2) for j,r in enumerate(ranked) if r["group"]==g)
                numeric(context,"discounted_exposure_share_"+g,h["discounted_exposure_share_"+g],exposure/total_weight)
        for pos,r in enumerate(ranked,1):
            actual_keys.add((*k,pos))
            ctx=f"{context}/#{pos}"
            pos_start=len(errors)
            saved=rank_index.get((*k,pos))
            sim_error=score_error=None
            if saved is None:
                eq(ctx,"posición histórica","presente","ausente")
            else:
                for historical,actual in (("artist_mbid","artist_mbid"),("artist_name","artist_name"),
                                          ("example_track","track_name"),("group","group")):
                    eq(ctx,historical,saved[historical],r[actual])
                sim_error=numeric(ctx,"content_similarity_proxy",saved["content_similarity_proxy"],r["similarity"])
                score_error=numeric(ctx,"ranking_score",saved["ranking_score"],r["score"])
                if sim_error is not None:
                    max_sim=max(max_sim,sim_error)
                if score_error is not None:
                    max_score=max(max_score,score_error)
            positions.append(dict(representation=k[0],profile=k[1],policy=k[2],position=pos,
                                  artist_mbid=r["artist_mbid"],artist_name=r["artist_name"],
                                  group=r["group"],similarity=r["similarity"],score=r["score"],
                                  similarity_error=sim_error,score_error=score_error,
                                  historical_match=len(errors)==pos_start))
        summaries.append(dict(representation=k[0],profile=k[1],policy=k[2],
                              eligible=len(pool),positions=len(ranked),relaxed=case["relaxed"],
                              historical_match=len(errors)==start))
    for k in sorted(set(rank_index)-actual_keys):
        eq("/".join(map(str,k)),"posición reconstruida","presente","ausente")
    return {"issues":errors,"positions":positions,"scenarios":summaries,
            "max_similarity_error":max_sim,"max_score_error":max_score}


def compare_engine(root,scenarios):
    """Cotejo separado; el cálculo independiente ya se ha completado."""
    from side_b_dashboard_core import SideBEngine, POLICIES as LIVE_POLICIES
    engine=SideBEngine(root,review_token="")
    names={name[0]:name for name in LIVE_POLICIES}
    if set(names)!={"A","B","C","D"}:
        raise ValueError("Políticas del motor incompatibles")
    issues=[]
    checked=0
    max_delta=0.0
    def eq(ctx,field,expected,actual):
        if expected!=actual:
            issues.append(dict(context=ctx,field=field,expected=expected,actual=actual))
    def near(ctx,field,expected,actual):
        nonlocal max_delta
        delta=abs(expected-actual)
        if math.isfinite(delta):
            max_delta=max(max_delta,delta)
        if not math.isfinite(delta) or delta>ENGINE_TOL:
            issues.append(dict(context=ctx,field=field,expected=expected,actual=actual))
    for k,case in scenarios.items():
        mode,profile,policy=k
        ctx="/".join(k)
        ranked,pool,relaxed=engine.recommendations(profile,names[policy[0]],MODES[mode],10,False)
        eq(ctx,"motor.cap_relaxed",case["relaxed"],bool(relaxed))
        eq(ctx,"motor.positions",[(j,r["artist_mbid"]) for j,r in enumerate(case["ranked"],1)],
           [(int(r.position),str(r.artist_mbid)) for r in ranked.itertuples(index=False)])
        by_id={str(r.artist_mbid):r for r in pool.itertuples(index=False)}
        eq(ctx,"motor.eligible_ids",sorted(r["artist_mbid"] for r in case["pool"]),sorted(by_id))
        eq(ctx,"motor.eligible_count",len(case["pool"]),len(pool))
        for r in case["pool"]:
            aid=r["artist_mbid"]
            if aid not in by_id:
                continue
            live=by_id[aid]
            path=f"{ctx}/{aid}"
            eq(path,"motor.group",r["group"],str(live.pop_group))
            eq(path,"motor.recording_mbid",r["recording_mbid"],str(live.recording_mbid))
            near(path,"motor.similarity",r["similarity"],float(live.content_similarity))
            near(path,"motor.percentile",r["percentile"],float(live.pop_percentile))
            near(path,"motor.score",r["score"],float(live.ranking_score))
            checked+=1
    return {"issues":issues,"candidate_checks":checked,"max_numeric_error":max_delta}


def build_report(root=ROOT):
    root=Path(root).resolve()
    integrity=check_integrity(root)
    scenarios=reconstruct(root)
    report=compare_history(scenarios,read_csv(root/RANKS),read_csv(root/DETAIL))
    engine=compare_engine(root,scenarios)
    report["issues"].extend(engine["issues"])
    for r in integrity:
        if r["expected"]!=r["actual"]:
            report["issues"].append(dict(context=r["path"],field="git_blob",expected=r["expected"],actual=r["actual"]))
    report["integrity"]=integrity
    report["engine_candidate_checks"]=engine["candidate_checks"]
    report["engine_max_numeric_error"]=engine["max_numeric_error"]
    report["historical_tolerance"]=HIST_TOL
    report["engine_tolerance"]=ENGINE_TOL
    report["matched_positions"]=sum(r["historical_match"] for r in report["positions"])
    report["matched_scenarios"]=sum(r["historical_match"] for r in report["scenarios"])
    report["relaxed_scenarios"]=sum(r["relaxed"] for r in report["scenarios"])
    report["passed"]=(not report["issues"] and report["matched_positions"]==476 and
                      report["matched_scenarios"]==48 and report["engine_candidate_checks"]==992 and
                      report["relaxed_scenarios"]==8)
    return report


def markdown(report):
    return ("### Regresión matemática independiente\n"
            f"**{'APROBADA' if report['passed'] else 'FALLA'}** · "
            f"{report['matched_positions']}/476 posiciones históricas · "
            f"{report['matched_scenarios']}/48 escenarios históricos.\n\n"
            f"Candidatos elegibles cotejados con el motor: {report['engine_candidate_checks']}; "
            f"escenarios con relajación: {report['relaxed_scenarios']}; "
            f"discrepancias: {len(report['issues'])}.\n\n"
            f"Error máximo histórico: similitud {report['max_similarity_error']:.12g}; "
            f"score {report['max_score_error']:.12g}. "
            f"Tolerancia absoluta histórica: {HIST_TOL:.12g}. "
            f"Error máximo frente al motor: {report['engine_max_numeric_error']:.12g}.\n\n"
            "Reconstrucción con biblioteca estándar; cotejo posterior con el motor, sin bloqueos. "
            "No certifica equidad ni preferencias humanas.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",required=True)
    parser.add_argument("--out",type=Path,help="Directorio externo opcional")
    args=parser.parse_args()
    try:
        report=build_report()
    except (ValueError,KeyError,OSError,TypeError,ArithmeticError) as exc:
        print(f"FALLA de reconstrucción: {type(exc).__name__}: {exc}")
        return 1
    print(markdown(report))
    if report["issues"]:
        print(json.dumps(report["issues"][:20],ensure_ascii=False,indent=2))
    if args.out:
        out=args.out.resolve()
        if out.is_relative_to(ROOT.resolve()):
            raise ValueError("Exportar fuera del repositorio")
        out.mkdir(parents=True,exist_ok=True)
        (out/"regresion_v020.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        for name,rows in (("posiciones_v020.csv",report["positions"]),("escenarios_v020.csv",report["scenarios"])):
            with (out/name).open("w",encoding="utf-8",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
    return int(not report["passed"])


if __name__=="__main__":
    raise SystemExit(main())
