"""SIDE B | Interfaz simple de Gradio para la auditoría ética musical.

Presenta primero las tareas que entiende un oyente, dejando el análisis avanzado
bajo acordeones. La fuente científica se mantiene intacta.
"""
from __future__ import annotations

from html import escape
from pathlib import Path

import gradio as gr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from side_b_dashboard_core import (
    GROUPS, GROUP_LABELS, POLICIES, REPRESENTATIONS, SideBEngine
)
from validar_integral_side_b import run_audit, markdown_report
from side_b_risk_register import load_risks, evaluate_risks, risk_markdown
from side_b_residual_risks import (load as load_residual, validate as validate_residual,
                                  evaluate as evaluate_residual, markdown as residual_markdown)
from side_b_weighted_exposure import calculate as calculate_weighted_exposure
from side_b_distributive_distance import calculate as calculate_distributive_distance
from side_b_policy_comparison import (calculate as calculate_policy_comparison, CRITERIA, winners, GOVERNANCE)
from side_b_cap_explanation import compare as compare_caps, explain as explain_cap
from side_b_governance import load as load_governance, validate as validate_governance
from side_b_complaints import ComplaintStore, CATEGORIES, ACTIONS, EVIDENCE, OUTCOMES, CONTEXT_NONE
from side_b_independent_regression import build_report as build_independent_report, markdown as independent_markdown
from side_b_environment import build_report as build_environment_report, markdown as environment_markdown

ROOT = Path(__file__).resolve().parent
ENGINE = SideBEngine(ROOT)
COMPLAINTS = ComplaintStore(ENGINE)
POL_A, POL_B, POL_C, POL_D = list(POLICIES)
REPRESENTATION = next(label for label, mode in REPRESENTATIONS.items() if mode == "with_sampling")
REPRESENTATION_LABELS = {
    "with_sampling": "Artista + etiqueta de muestreo (paper)",
    "artist_only": "Solo etiquetas del artista (robustez)",
}
REPRESENTATION_CSV = {
    "with_sampling": "original_con_muestreo",
    "artist_only": "solo_etiquetas_artista",
}
REPRESENTATION_CHOICES = [(REPRESENTATION_LABELS[mode], label)
                          for label, mode in REPRESENTATIONS.items()]

def _representation_label(name: str) -> str:
    return REPRESENTATION_LABELS[REPRESENTATIONS[name]]

def _representation_context(name: str) -> str:
    if REPRESENTATIONS[name] == "with_sampling":
        return "Vector TF-IDF: etiquetas del artista y etiqueta de muestreo; esta última no valida el género de la canción."
    return "Vector TF-IDF: solo etiquetas del artista, sin etiqueta de muestreo; la lista de candidatos puede cambiar."

PROFILE_OPTIONS = [(name.title() if name != "hip hop" else "Hip-hop", name) for name in ENGINE.profiles]

GROUP_COLORS = {"low_observed": "#159d85", "medium_observed": "#ca922f", "high_observed": "#8671c6"}

CSS = """
.gradio-container {max-width: 1080px !important; margin: 0 auto !important;}
#side-hero {padding: 30px 32px; border-radius: 20px; background: linear-gradient(115deg,#101f2f,#173c44);
            color:#fff !important; margin-bottom:14px;}
#side-hero h1 {font-size:2.55rem; color:#fff !important; margin:4px 0 4px; letter-spacing:.06em;}
#side-hero .eyebrow {font-size:.78rem; color:#9fe8d7; letter-spacing:.16em; font-weight:700;}
#side-hero p {color:#d2e2e7 !important; font-size:1rem; margin:0;}
#side-hero .subnote {color:#a9bfca !important; font-size:.85rem; margin-top:8px;}
#steps {display:grid; grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:7px 0 16px;}
#steps > div {padding:12px 16px; background:var(--block-background-fill, #f3f5f7);
               border:1px solid var(--border-color-primary, #e3e5e8);border-radius:12px;font-size:.89rem;}
#steps span {display:inline-block; width:24px; height:24px; margin-right:6px; border-radius:50%;
             background:#157b70;color:white;text-align:center;line-height:24px;font-weight:700;}
.sb-section-title {font-size:1.15rem;font-weight:750;margin:6px 0;}
.sb-muted {font-size:.88rem;opacity:.85;}
.sb-cards {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;}
.sb-artist {border-radius:14px;border:1px solid var(--border-color-primary, #e2e5e9);
             padding:15px;background:var(--block-background-fill, white);min-width:0;}
.sb-artist .sb-rank {color:#159d85;font-size:.8rem;font-weight:700;}
.sb-artist .sb-name {font-size:1.08rem;font-weight:750;margin:4px 0;overflow-wrap:anywhere;}
.sb-artist .sb-song {opacity:.77;font-size:.84rem;overflow-wrap:anywhere;}
.sb-chip {font-size:.72rem;padding:3px 8px;border-radius:999px;border:1px solid currentColor;white-space:nowrap;}
.sb-low {color:#138971}.sb-medium {color:#ab7b28}.sb-high {color:#8567b9}
.sb-summary-grid {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:10px 0;}
.sb-stat {padding:14px;border:1px solid var(--border-color-primary, #e2e5e9);
          border-radius:12px;background:var(--block-background-fill, white);}
.sb-stat strong {display:block;font-size:1.65rem;line-height:1.2;margin:2px 0;}
.sb-stat small {opacity:.78;}
.sb-footnote {opacity:.77;font-size:.83rem;margin-top:9px;}
@media(max-width:700px) {#steps,.sb-cards,.sb-summary-grid{grid-template-columns:1fr;}
    #side-hero{padding:20px;} #side-hero h1{font-size:1.95rem;}}
"""


def _policy_simple(label: str) -> str:
    return POL_A if label == "Priorizar artistas conocidos" else POL_C


def _exposure_figure(ranked: pd.DataFrame, pool: pd.DataFrame, context: str):
    fig, ax = plt.subplots(figsize=(7.2, 3.3), layout="constrained")
    if ranked.empty:
        ax.text(.5,.5,"No hay candidatos para este estilo",ha="center",va="center");ax.axis("off")
        ax.set_title(context, fontsize=10)
        return fig
    x = np.arange(3)
    take = [int((ranked.pop_group == g).sum()) for g in GROUPS]
    eligible = [int((pool.pop_group == g).sum()) for g in GROUPS]
    ax.bar(x-.19, eligible, .35, color="#aebbc3", label="Disponibles")
    ax.bar(x+.19, take, .35, color=[GROUP_COLORS[g] for g in GROUPS], label="Recomendados")
    ax.set_xticks(x,["Baja","Media","Alta"])
    ax.set_ylabel("Artistas")
    ax.set_title("¿A quién está mostrando el algoritmo?\n" + context,fontsize=11)
    ax.legend(frameon=False,fontsize=9);ax.spines[['top','right']].set_visible(False)
    return fig


def _comparison_figure(frame: pd.DataFrame, context: str):
    fig, ax = plt.subplots(figsize=(7.4, 3.35), layout="constrained")
    if frame.empty:
        ax.axis("off"); ax.set_title(context, fontsize=10); return fig
    policies=list(dict.fromkeys(frame["Política"].tolist()))
    x=np.arange(3)
    for j, pol in enumerate(policies):
        numbers=[int(frame.loc[(frame["Política"]==pol)&(frame["Popularidad"]==GROUP_LABELS[g]),"Apariciones"].sum()) for g in GROUPS]
        ax.bar(x+(-.19 if j==0 else .19),numbers,.36,label=f"Modelo {pol}")
    ax.set_xticks(x,["Baja","Media","Alta"]);ax.set_ylabel("Recomendaciones")
    ax.set_title("Puestos por nivel de popularidad\n" + context,fontsize=11)
    ax.legend(frameon=False,fontsize=9);ax.spines[['top','right']].set_visible(False)
    return fig


def _overall_data(representation_name: str) -> pd.DataFrame:
    """Resultados históricos de robustez, sin recomputar ni aplicar bloqueos."""
    source = pd.read_csv(ROOT / "data/robustez_v0_2/robustness_overall.csv")
    key = REPRESENTATION_CSV[REPRESENTATIONS[representation_name]]
    data = source.loc[source.representation == key].copy()
    if len(data) != 4 or set(data.policy.str.split("_").str[0]) != set("ABCD"):
        raise ValueError("Faltan políticas históricas para la representación")
    if not (data[[f"positions_{g}" for g in GROUPS]].sum(axis=1) == data.total_positions).all():
        raise ValueError("Conteos históricos incoherentes")
    return data.sort_values("policy").reset_index(drop=True)


def _weighted_view(representation_name: str, profile: str = "Todos los perfiles"):
    by_profile, overall = calculate_weighted_exposure(ROOT)
    key = REPRESENTATION_CSV[REPRESENTATIONS[representation_name]]
    rows = overall if profile == "Todos los perfiles" else by_profile
    data = pd.DataFrame([r for r in rows if r["representation"] == key
                         and (profile == "Todos los perfiles" or r["profile"] == profile)])
    if data.empty:
        raise ValueError("Perfil histórico no reconocido")
    fig, ax = plt.subplots(figsize=(8, 3.8), layout="constrained")
    x = np.arange(4)
    high = data.loc[data.group == "high_observed"].sort_values("policy")
    ax.bar(x-.19, high.count_share*100, .35, color="#aebbc3", label="Proporción de puestos")
    ax.bar(x+.19, high.exposure_share*100, .35, color=GROUP_COLORS["high_observed"],
           label="Exposición ponderada")
    ax.set_xticks(x, [p[0] for p in high.policy])
    ax.set_ylabel("Porcentaje del tercil alto")
    ax.set_ylim(0, 100)
    ax.set_title("Tercil alto · " + profile + "\n" + _representation_label(representation_name), fontsize=11)
    ax.legend(frameon=False, fontsize=9)
    ax.spines[["top","right"]].set_visible(False)
    table = pd.DataFrame({
        "Representación": _representation_label(representation_name),
        "Perfil": profile,
        "Política": data.policy.str[0],
        "Tercil": data.group.map(GROUP_LABELS),
        "Puestos": data.positions,
        "Total puestos": data.total_positions,
        "% puestos": (100*data.count_share).round(2),
        "Peso acumulado": data.weight_sum.round(6),
        "% exposición ponderada": (100*data.exposure_share).round(2),
    })
    note = ("**" + _representation_label(representation_name) + " · " + profile +
            " · Top-10 histórico.** Los pesos se reinician por consulta. "
            "La proporción ponderada divide la suma de pesos del tercil por la suma total. "
            "Se muestran los tres terciles y las cuatro políticas, sin decisiones de supervisión. "
            "La atención es supuesta; no representa clics ni escuchas reales.")
    return fig, table, note


def _distributive_view(representation_name: str, profile: str = "Todos los perfiles"):
    by_profile, overall = calculate_distributive_distance(ROOT)
    key = REPRESENTATION_CSV[REPRESENTATIONS[representation_name]]
    all_profiles = profile == "Todos los perfiles"
    rows = overall if all_profiles else by_profile
    data = pd.DataFrame([r for r in rows if r["representation"] == key
                         and (all_profiles or r["profile"] == profile)]).sort_values("policy")
    if len(data) != 4:
        raise ValueError("Perfil distributivo no reconocido")
    field = "mean_distance" if all_profiles else "distance"
    codes = data.policy.str[0].tolist()
    label = _representation_label(representation_name)
    fig, ax = plt.subplots(figsize=(8,3.4), layout="constrained")
    bars = ax.bar(codes, data[field], color=["#159d85" if v == data[field].min()
                                             else "#aebbc3" for v in data[field]])
    ax.bar_label(bars, fmt="%.3f", padding=3)
    ax.set_ylim(0,1.05)
    ax.set_ylabel("Distancia (0 a 1)")
    ax.set_title(("Media de seis perfiles" if all_profiles else profile) +
                 " · distancia distributiva\n" + label, fontsize=11)
    ax.spines[["top","right"]].set_visible(False)
    dist_fig, bx = plt.subplots(figsize=(8,3.7), layout="constrained")
    labels = ["Elegibles", *codes]
    bottom = np.zeros(5)
    for g in GROUPS:
        vals = 100*np.array([data.iloc[0]["eligible_share_"+g], *data["exposure_share_"+g]])
        bx.bar(labels, vals, bottom=bottom, color=GROUP_COLORS[g], label=GROUP_LABELS[g])
        bottom += vals
    bx.set_ylim(0,100)
    bx.set_ylabel("Proporción (%)")
    bx.set_title(("Promedio de distribuciones por perfil" if all_profiles else profile) +
                 " · referencia y exposición\n" + label, fontsize=11)
    bx.legend(ncol=3, frameon=False, fontsize=9)
    bx.spines[["top","right"]].set_visible(False)
    table_rows = []
    for r in data.to_dict("records"):
        for g in GROUPS:
            entry = {"Representación":label,"Perfil":profile,"Política":r["policy"][0],
                     "Tercil":GROUP_LABELS[g], "% elegibles":round(100*r["eligible_share_"+g],2),
                     "% exposición ponderada":round(100*r["exposure_share_"+g],2),
                     "Distancia de política":round(r[field],6)}
            if not all_profiles:
                entry["Artistas elegibles del tercil"] = r["eligible_"+g]
                entry["Total elegibles"] = r["eligible_total"]
            table_rows.append(entry)
    note = ("**" + label + " · " + profile + " · Top-10 histórico.** "
            "D = mitad de la suma de diferencias absolutas entre exposición ponderada y proporción elegible. "
            "Menor distancia significa mayor proximidad a esta referencia, no equidad universal. ")
    if all_profiles:
        note += ("La distancia mostrada es la media de las seis distancias individuales, "
                 "no la distancia entre las distribuciones promedio del gráfico. Cada perfil pesa igual. ")
    note += "La referencia hereda sesgos de muestreo y cobertura; no es un objetivo acordado con los afectados."
    return fig, dist_fig, pd.DataFrame(table_rows), note


def _policy_comparison_view(representation_name: str, criterion: str):
    key=REPRESENTATION_CSV[REPRESENTATIONS[representation_name]]
    rows=[r for r in calculate_policy_comparison(ROOT) if r["representation"]==key]
    spec=CRITERIA[criterion]
    best=winners(rows,criterion)
    labels=[r["policy"][0] for r in rows]
    scale=100 if criterion=="high_exposure_share" else 1
    values=[r[criterion]*scale for r in rows]
    fig,ax=plt.subplots(figsize=(8,3.7),layout="constrained")
    bars=ax.bar(labels,values,color=["#159d85" if p in best else "#aebbc3" for p in labels])
    fmt="%."+str(spec["decimals"])+"f"+("%%" if scale==100 else "")
    ax.bar_label(bars,fmt=fmt,padding=3,fontsize=9)
    ax.set_ylim(0,max(values)*1.2 if max(values)>0 else 1)
    ax.set_title(spec["label"]+"\n"+_representation_label(representation_name),fontsize=11)
    ax.set_ylabel("Porcentaje" if scale==100 else "Valor del criterio")
    ax.spines[["top","right"]].set_visible(False)
    table=pd.DataFrame([{
        "Representación":_representation_label(representation_name),
        "Política":r["policy"][0],"Puestos totales":r["total_positions"],
        "Similitud textual (↑)":round(r["similarity_proxy"],6),
        "Distancia media (↓)":round(r["mean_distance"],6),
        "Artistas distintos (↑)":r["unique_artists"],
        "Exposición alta % (↓)":round(100*r["high_exposure_share"],2),
        "Puestos tercil bajo (↑)":r["low_positions"],
        "No dominada": "Sí" if r["pareto_optimal"]=="true" else "No",
        "Dominada por":r["dominated_by"].replace("|",", ") or "—",
    } for r in rows])
    note=("**Política destacada según el criterio: "+", ".join(best)+".** "+
          ("Mayor" if spec["direction"]==1 else "Menor")+" valor es preferible bajo este objetivo.\n\n"+
          "**A quién favorece:** "+spec["benefit"]+"\n\n"+
          "**Compromiso y límite:** "+spec["tradeoff"]+"\n\n"+
          "**Evidencia para revisar:** "+spec["review"]+"\n\n"+
          "**Análisis multicriterio:** no dominadas = "+
          ", ".join(r["policy"][0] for r in rows if r["pareto_optimal"]=="true")+
          ". Una política dominada es igual o peor en los cinco objetivos elegidos y peor en al menos uno "
          "respecto a otra. No se asignan pesos y no se elige automáticamente una política; "
          "la frontera depende de los objetivos seleccionados. ")
    return fig,table,note


def _cap_choices(representation_name, profile, pair, k):
    rows,_ = compare_caps(ENGINE,profile,REPRESENTATIONS[representation_name],pair,int(k))
    order={"excluido":0,"incorporado":1,"desciende":2,"asciende":3,"sin_cambio":4,
           "fuera_de_ambos":5,"no_elegible":6}
    rows.sort(key=lambda r:(order[r["effect"]],r["artist_name"],r["artist_mbid"]))
    return [(f"{r['artist_name']} · {r['effect'].replace('_',' ')}",r["artist_mbid"]) for r in rows]


def _cap_view(representation_name,profile,pair,k,artist_id):
    rows,meta=compare_caps(ENGINE,profile,REPRESENTATIONS[representation_name],pair,int(k))
    row=next((r for r in rows if r["artist_mbid"]==artist_id),None)
    if row is None:
        return "Selecciona un artista válido para esta consulta.",pd.DataFrame()
    def pos(p):
        return f"#{p}" if p is not None else "Fuera del ranking"
    score=f"{row['score']:.6f}" if row["score"] is not None else "No calculada para selección (no elegible)"
    text=(f"### {escape(row['artist_name'])}\n\n"
          f"**{_representation_label(representation_name)} · {escape(profile)} · Top-{int(k)}.** "
          f"Peso de popularidad fijo: {meta['weight']:.0%}. "
          f"**{pair[0]} (sin cupo):** {pos(row['position_without'])}. "
          f"**{pair[1]} (con cupo):** {pos(row['position_with'])}.\n\n"
          f"**Tercil:** {GROUP_LABELS[row['group']]}. **Puntuación compartida:** {score}. "
          f"**Efecto:** {row['effect'].replace('_',' ')}.\n\n"
          f"**Límite inicial:** {meta['initial_cap']} por tercil; {meta['eligible_total']} elegibles. "
          f"Primera pasada: {meta['first_pass_selected']}/{meta['target']} puestos posibles. "
          f"**Relajación:** {'sí' if meta['relaxed'] else 'no'}.\n\n"
          +explain_cap(row,meta)+"\n\n"
          "Comparación algorítmica de solo lectura; sin bloqueos de supervisión. "
          "No demuestra preferencias humanas ni justicia individual.")
    table=pd.DataFrame([{
        "Artista":r["artist_name"],"Tercil":GROUP_LABELS[r["group"]],
        "Puesto por puntuación":r["score_rank"],"Sin cupo":r["position_without"],
        "Con cupo":r["position_with"],"Primera pasada":r["first_pass"].replace("_"," "),
        "Ocupación previa de su tercil":r["group_count_before"],
        "Segunda pasada":r["second_pass"].replace("_"," "),
        "Ocupación antes de recuperar":r["relaxation_count_before"],
        "Efecto":r["effect"].replace("_"," "),
    } for r in sorted(rows,key=lambda r:(r["score_rank"] is None,r["score_rank"] or 0,r["artist_name"]))])
    return text,table


def _cap_reset(representation_name,profile,pair,k):
    choices=_cap_choices(representation_name,profile,pair,k)
    selected=choices[0][1] if choices else None
    note,table=_cap_view(representation_name,profile,pair,k,selected)
    return gr.Dropdown(choices=choices,value=selected),note,table


def _audit_cards(representation_name: str) -> str:
    data = _overall_data(representation_name).set_index("policy")
    cards = []
    shares = []
    for code in ("A", "C"):
        row = data.loc[data.index.str.startswith(code + "_")].iloc[0]
        high, total = int(row.positions_high_observed), int(row.total_positions)
        pct = 100 * high / total
        shares.append(pct)
        cards.append(f"<div class='sb-stat'><small>Modelo {code} · popularidad alta</small>"
                     f"<strong>{high}/{total}</strong><small>{pct:.2f} % de los puestos</small></div>")
    cards.append(f"<div class='sb-stat'><small>Reducción A → C</small>"
                 f"<strong>{shares[0]-shares[1]:.2f}</strong><small>puntos porcentuales</small></div>")
    label = escape(_representation_label(representation_name))
    return (f"<div class='sb-section-title'>{label}</div>"
            "<div class='sb-summary-grid'>" + "".join(cards) + "</div>"
            "<div class='sb-footnote'>Seis consultas fijas · Top-10 · sin decisiones de supervisión.</div>")


def _audit_both_scenarios() -> str:
    lines = ["| Representación | A: tercil alto | C: tercil alto | Reducción (pp) |",
             "|---|---:|---:|---:|"]
    for name in (REPRESENTATION, next(n for n, m in REPRESENTATIONS.items() if m == "artist_only")):
        data = _overall_data(name)
        a = data.loc[data.policy.str.startswith("A_")].iloc[0]
        c = data.loc[data.policy.str.startswith("C_")].iloc[0]
        ap = 100 * a.positions_high_observed / a.total_positions
        cp = 100 * c.positions_high_observed / c.total_positions
        lines.append(f"| {_representation_label(name)} | {a.positions_high_observed}/{a.total_positions} ({ap:.2f} %) | "
                     f"{c.positions_high_observed}/{c.total_positions} ({cp:.2f} %) | {ap-cp:.2f} |")
    lines.append("\nEn el modo de robustez, el perfil latino tiene nueve candidatos elegibles; "
                 "por eso se obtienen 59 puestos por política, en lugar de 60. No son muestras idénticas.")
    return "\n".join(lines)


def _overall_figure(representation_name: str):
    data = _overall_data(representation_name)
    fig,ax=plt.subplots(figsize=(8,3.45),layout="constrained")
    x=np.arange(len(data));width=.24
    for j, group in enumerate(GROUPS):
        ax.bar(x+(j-1)*width, data[f"positions_{group}"].astype(float).to_numpy(),width,
               color=GROUP_COLORS[group],label=GROUP_LABELS[group])
    ax.set_xticks(x,[str(p).split("_")[0] for p in data.policy]);ax.set_ylabel("Posiciones en Top-10")
    ax.set_title("Cuatro políticas · seis perfiles · Top-10\n" + _representation_label(representation_name),fontsize=11)
    ax.legend(ncol=3,frameon=False,fontsize=9);ax.spines[['top','right']].set_visible(False)
    return fig


def _card_html(r: pd.Series) -> str:
    name=escape(str(r.artist_name))
    audit=ENGINE.illustration(str(r.artist_mbid))
    title=escape(str(audit["display_example"]))
    group=str(r.pop_group)
    g_label=GROUP_LABELS.get(group,"Sin grupo")
    g_cls={"low_observed":"sb-low","medium_observed":"sb-medium","high_observed":"sb-high"}.get(group,"")
    # Únicamente mostramos alertas importantes; el detalle queda en Auditoría.
    if audit["display_quality"] == "sin_ejemplo":
        title="⚠ Sin canción ilustrativa revisable en la muestra"
    elif "no coinciden exactamente" in audit["display_reason"]:
        title += " · ⚠ género de esta grabación sin correspondencia confirmada"
    return (f"<div class='sb-artist'><div class='sb-rank'>#{int(r.position)} · Artista recomendado</div>"
            f"<div class='sb-name'>{name}</div><div class='sb-song'>Ejemplo del catálogo: {title}</div>"
            f"<div style='margin-top:11px'><span class='sb-chip {g_cls}'>Popularidad {g_label.lower()}</span></div></div>")


def _discover(profile: str, preference: str, representation_name: str, top_k: int):
    policy = _policy_simple(preference)
    representation=REPRESENTATIONS[representation_name]
    ranked,pool,relaxed=ENGINE.recommendations(profile,policy,representation,int(top_k),apply_review_blocks=True)
    context = f"{_representation_label(representation_name)} · {profile} · Top-{int(top_k)} · {policy.split(chr(32))[0]}"
    if ranked.empty:
        return "<div class='sb-artist'>No se encontraron artistas compatibles con este estilo.</div>", f"**{context}**. No hay recomendaciones para este filtro.", _exposure_figure(ranked,pool,context),gr.Dropdown(choices=[],value=None)
    cards="<div class='sb-cards'>"+"".join(_card_html(r) for _,r in ranked.iterrows())+"</div>"
    names={"Priorizar artistas conocidos":"Modelo A · da más peso a la popularidad",
           "Descubrir música menos conocida":"Modelo C · reduce el peso de la popularidad"}
    info=(f"**{context}** · {len(ranked)} artistas recomendados de {len(pool)} compatibles. "
          f"{names[preference]}. Las canciones son ejemplos del catálogo, no una garantía del género ni de escucha verificada.")
    if len(ranked)<top_k:
        info+=f" Solo existen {len(pool)} candidatos compatibles: no rellenamos la lista artificialmente."
    if relaxed:
        info+=" Se relajó el límite por grupo al generar la lista."
    choices=[(f"#{int(r.position)} {r.artist_name}",str(r.artist_mbid)) for _,r in ranked.iterrows()]
    return cards,info,_exposure_figure(ranked,pool,context),gr.Dropdown(choices=choices,value=choices[0][1])


def _discover_view(profile, preference, representation_name, top_k):
    return (*_discover(profile, preference, representation_name, top_k), "")


def _explain(profile: str, preference: str, representation_name: str, top_k: int, artist_id: str):
    if not artist_id:
        return "Elige un artista para mostrar su explicación."
    try:
        item=ENGINE.explain_candidate(profile,_policy_simple(preference),
                 REPRESENTATIONS[representation_name],artist_id,int(top_k),True)
    except ValueError:
        return "La lista cambió. Pulsa **Ver recomendaciones** otra vez."
    tags=", ".join(escape(t) for t in item["matched_tags"]) or "No hay etiqueta exacta; coincidencia calculada por TF-IDF"
    shown=ENGINE.illustration(artist_id)
    note=escape(shown["display_reason"])
    song=escape(shown["display_example"])
    changed=" Se conservó el registro original del experimento." if shown["example_changed"] else ""
    return (f"### {escape(item['artist_name'])} · Puesto #{item['rank']}\n\n"
            f"**Representación:** {_representation_label(representation_name)}. {_representation_context(representation_name)}\n\n"
            f"**Coincidencia con el perfil {escape(profile)}:** {tags}.\n\n"
            f"**Desglose de puntuación:** similitud {item['similarity']:.4f} × "
            f"{item['similarity_weight']:.0%} = {item['similarity_contribution']:.4f}; "
            f"popularidad percentil {item['pop_percentile']:.4f} × "
            f"{item['popularity_weight']:.0%} = {item['popularity_contribution']:.4f}. "
            f"**Total: {item['total_score']:.4f}**.\n\n"
            f"**Grupo:** {item['pop_group']} · **candidatos elegibles:** {item['population']}. "
            f"{'Se aplicó un tope por popularidad. ' if item['has_group_cap'] else ''}"
            f"{'El tope se relajó por falta de candidatos. ' if item['cap_relaxed'] else ''}\n\n"
            f"**Ejemplo visible del catálogo:** {song}. Estado: `{shown['display_quality']}`. "
            f"Nota de calidad: {note}.{changed} "
            "La similitud no se calcula con audio ni gustos comprobados.\n\n"
            f"*{item['note']}*")


def _compare(profile: str, left: str, right: str,representation_name: str, top_k: int):
    m,t,detail,note=ENGINE.group_comparison(profile,left,right,REPRESENTATIONS[representation_name],int(top_k))
    names={left:left.split(" · ")[0],right:right.split(" · ")[0]}
    context = f"{_representation_label(representation_name)} · {profile} · Top-{int(top_k)}"
    blocks=[]
    for idx,pol in enumerate((left,right)):
        code=names[pol]
        counts={g:int(m.loc[(m['Política']==code)&(m['Popularidad']==GROUP_LABELS[g]),'Apariciones'].sum()) for g in GROUPS}
        score=t.iloc[0]["Similitud A" if idx==0 else "Similitud B"]
        actual_n=int(t.iloc[0]["Recomendaciones A" if idx==0 else "Recomendaciones B"])
        blocks.append(f"<div class='sb-stat'><small>Modelo {escape(code)}</small>"
                      f"<strong>{counts[GROUPS[0]]} <span style='font-size:.75rem'>/ {actual_n}</span></strong>"
                      f"<small>Artistas de popularidad baja · similitud {score}</small></div>")
    available=int(t.iloc[0].Elegibles)
    center=f"<div class='sb-stat'><small>Mismo conjunto de candidatos</small><strong>{available}</strong><small>Artistas compatibles con {escape(profile)}</small></div>"
    summary="<div class='sb-summary-grid'>"+blocks[0]+blocks[1]+center+"</div>"
    explanation=(f"**{context} · {names[left]} frente a {names[right]}**. "
                 "**Cómo leerlo:** los dos modelos parten de los mismos artistas elegibles. "
                 "La gráfica compara cuántas posiciones recibieron los grupos de popularidad baja, media y alta. "
                 "Eso mide exposición, **no demuestra por sí solo justicia ni preferencias reales**.")
    if available<top_k:
        explanation+=f" En este perfil solo hay **{available} candidatos** para {top_k} posiciones."
    for frame in (m,detail):
        frame.insert(0,"Representación",_representation_label(representation_name))
        frame.insert(1,"Perfil",profile)
        frame.insert(2,"Top-K solicitado",int(top_k))
    return summary,_comparison_figure(m,context),explanation,m,detail


def _evaluation_note(real: pd.DataFrame) -> str:
    """No publicar resultados humanos en esta edición, incluso si existen archivos locales."""
    return ("**Evaluación humana:** evidencia retirada de la edición pública. "
            "No se muestran resultados ni se comparan preferencias A/C sin autorización verificable. "
            "Protocolo futuro: NE (no evaluado), omisión en blanco y fila ausente se distinguen; "
            "no se imputan ceros. La comparación A/C exige valorar toda la unión de candidatos. "
            "Los denominadores provienen de asignaciones previas, no de respuestas entregadas. "
            "Consulta docs/informes/PROTOCOLO_EVALUACION_V022.md.")


def _integral_diagnostic():
    return markdown_report(run_audit(ROOT))


def _environment_diagnostic():
    try:
        report=build_environment_report(ROOT)
        return environment_markdown(report),pd.DataFrame(report["packages"])
    except (ValueError,KeyError,OSError,TypeError) as e:
        return "FALLA de verificación: "+escape(str(e)),pd.DataFrame()


def _independent_diagnostic():
    try:
        report=build_independent_report(ROOT)
        return independent_markdown(report),pd.DataFrame(report["scenarios"]),pd.DataFrame(report["issues"])
    except (ValueError,KeyError,OSError,TypeError,ArithmeticError) as e:
        return "FALLA de reconstrucción: "+escape(str(e)),pd.DataFrame(),pd.DataFrame()


def _eligible_dropdown(profile: str, representation_name: str, policy: str):
    representation=REPRESENTATIONS[representation_name]
    ranked,pool,_=ENGINE.recommendations(profile,policy,representation,10)
    top_ids=set(ranked.artist_mbid)
    choices=[(f"Top-10 #{int(r.position)} · {r.artist_name}",str(r.artist_mbid))
             for r in ranked.itertuples(index=False)]
    choices.extend((f"Otro elegible · {r.artist_name}",str(r.artist_mbid))
                   for r in pool.loc[~pool.artist_mbid.isin(top_ids)].sort_values('artist_name').itertuples(index=False))
    return gr.Dropdown(choices=choices,value=choices[0][1] if choices else None)


def _oversight_save(alias,profile,policy,representation_name,artist_id,decision,reason,access_token):
    """Autorizar la acción antes de mostrar historial; nunca devolver la clave al cliente."""
    try:
        msg=ENGINE.review(alias,profile,policy,REPRESENTATIONS[representation_name],artist_id,decision,reason,access_token)
        history=ENGINE.history_for(access_token)
    except (ValueError,OSError,PermissionError) as e:
        msg=f"No se pudo guardar: {escape(str(e))}"
        history=pd.DataFrame()
    return msg,history,gr.update(value="")


def _oversight_history(access_token):
    try:
        history=ENGINE.history_for(access_token)
        return (f"Registro verificado: {len(history)} últimos eventos visibles. "
                "Las firmas comprueban modificaciones internas, pero no sustituyen un respaldo externo."),history,gr.update(value="")
    except (ValueError,OSError,PermissionError) as e:
        return f"No se pudo verificar el historial: {escape(str(e))}",pd.DataFrame(),gr.update(value="")


def _complaint_tables(token, case_id=None):
    cases=COMPLAINTS.cases(token)
    summary=pd.DataFrame([{"Caso":r["case_id"],"Categoría":r["category"],"Prioridad":r["priority"],
                           "Estado":r["state"],"Rol previsto":r["owner"],"Perfil":r["profile"],
                           "Representación":r["representation"],"Política":r["policy"],
                           "Artista (MBID)":r["artist_mbid"],"Objetivo de revisión UTC":r["target_utc"],
                           "Vencido":"Sí" if r["overdue"] else "No"} for r in cases])
    history=pd.DataFrame([{k:r[k] for k in ("sequence","case_id","timestamp_utc","action","state",
                           "reason","evidence","outcome")} for r in COMPLAINTS.history(token,case_id)])
    return summary,history


def _complaint_register(category,profile,representation,policy,artist_id,token):
    try:
        cid=COMPLAINTS.register(category,profile,representation,policy,artist_id,token)
        summary,history=_complaint_tables(token,cid)
        return "Expediente local registrado: "+cid,summary,history,cid,gr.update(value="")
    except (ValueError,OSError,PermissionError) as e:
        return "No se pudo registrar: "+escape(str(e)),pd.DataFrame(),pd.DataFrame(),"",gr.update(value="")


def _complaint_transition(cid,action,reason,evidence,outcome,token):
    try:
        state=COMPLAINTS.transition(cid.strip(),action,reason,evidence,outcome,token)
        summary,history=_complaint_tables(token,cid.strip())
        return "Estado registrado: "+state+". No modifica el ranking.",summary,history,gr.update(value="")
    except (ValueError,OSError,PermissionError) as e:
        return "No se pudo registrar: "+escape(str(e)),pd.DataFrame(),pd.DataFrame(),gr.update(value="")


def _complaint_history(cid,token):
    try:
        summary,history=_complaint_tables(token,cid.strip() or None)
        return "Historial local verificado. No acredita identidades ni completitud externa.",summary,history,gr.update(value="")
    except (ValueError,OSError,PermissionError) as e:
        return "No se pudo consultar: "+escape(str(e)),pd.DataFrame(),pd.DataFrame(),gr.update(value="")


def _risk_table():
    """Vista breve; el diagnóstico de los controles se ejecuta a petición."""
    risks = load_risks(ROOT)
    return pd.DataFrame([{
        "ID": r["id"], "Riesgo": r["riesgo"],
        "Prioridad inicial": f"{r['prioridad_estimada']}/25 ({r['severidad']})",
        "Responsable": r["responsable_rol"], "Próximo paso": r["accion_pendiente"]
    } for r in risks])


def _risk_diagnostic():
    return residual_markdown(evaluate_residual(ROOT))


def _residual_table():
    rows=validate_residual(load_residual(ROOT),ROOT)
    return pd.DataFrame([{"ID":r["id"],"Prioridad inicial":r["initial_probability"]*r["initial_impact"],
                          "Residual provisional":r["residual_priority"],"Justificación":r["justification"],
                          "Responsable":r["owner"],"Decisión":"Pendiente de revisión humana"}
                         for r in sorted(rows,key=lambda r:(-r["residual_priority"],r["id"]))])


def _residual_detail(rid):
    row=next(r for r in validate_residual(load_residual(ROOT),ROOT) if r["id"]==rid)
    table=pd.DataFrame([{"Criterio":g["id"],"Condición":g["criterion"],"Evidencia requerida":g["required_evidence"],
                         "Estado":"Pendiente"} for g in row["closure_criteria"]])
    note=("**Controles documentados:** "+row["mitigations"]+"\n\n"+
          "**Riesgo que permanece:** "+row["justification"]+"\n\n"+
          "**Decisión:** pendiente; "+row["approval_role"]+"; revisión: "+row["review_role"]+
          ". La referencia inicial se conserva provisionalmente. No se afirma reducción cuantificada.")
    return note,table


def _robustness(profile,representation_name):
    source=pd.read_csv(ROOT / "data" / "robustez_v0_2" / "robustness_by_profile.csv")
    representation=REPRESENTATION_CSV[REPRESENTATIONS[representation_name]]
    filtered=source.loc[(source.profile==profile)&(source.representation==representation)].copy()
    return pd.DataFrame({
        "Representación":_representation_label(representation_name),
        "Perfil":profile,
        "Modelo":filtered.policy.str.split('_').str[0],
        "Elegibles":filtered.eligible_total,
        "Recomendaciones":filtered.recommended_n,
        "Pop. baja":filtered.topk_low_observed,
        "Pop. media":filtered.topk_medium_observed,
        "Pop. alta":filtered.topk_high_observed,
        "Similitud (aprox.)":filtered.mean_similarity_proxy.round(3),
    })


def _governance_view():
    record=load_governance(ROOT)
    stats=validate_governance(record,ROOT)
    actors=pd.DataFrame([{"Actor":r["name"],"Interés":r["interest"],"Riesgo":r["risk"],
                         "Participación propuesta":r["participation"],"Evidencia":r["evidence"]}
                         for r in record["stakeholders"]])
    raci=pd.DataFrame([{"Actividad":r["activity"],"Desarrollador":r["developer"],
                        "Responsable":r["owner"],"Auditor":r["auditor"],"Afectados":r["affected"],
                        "Proveedores":r["providers"]} for r in record["raci"]])
    inventory=pd.DataFrame([{"Fuente":r["source"],"Campos":", ".join(r["fields"]),
                             "Licencia o alcance":r["license"],"Condiciones":r["conditions"]}
                             for r in record["field_groups"]])
    controls=pd.DataFrame([{"Control":r["id"],"Estado":r["state"],"Evidencia y límites":r["evidence"]}
                            for r in record["controls"]])
    note=(f"**Revisión documental: {record['reviewed_on']} · {stats['columns']} columnas clasificadas.** "
          "RACI propuesto, participación externa no verificada. Validación estructural, no dictamen jurídico. "
          "No hay autorización comercial ni de despliegue público.\n\n"
          "Fuentes oficiales (los términos completos de ListenBrainz no fueron accesibles):\n"+
          "\n".join(f"- [{r['id']}]({r['url']}) — {r['status'].replace('_',' ')}" for r in record["sources"]))
    return note,actors,raci,inventory,controls


def create_app():
    with gr.Blocks(title="SIDE B · Descubre lo que el algoritmo oculta") as app:
        gr.HTML("""<section id='side-hero'>
            <div class='eyebrow'>SIDE B · PROYECTO ACADÉMICO</div>
            <h1>La música tiene otro lado.</h1>
            <p>Descubre artistas y compara cómo una IA decide quién merece ser escuchado.</p>
            <p class='subnote'>72 artistas · 576 grabaciones · Auditoría de popularidad</p>
        </section><div id='steps'>
            <div><span>1</span> Descubre artistas</div>
            <div><span>2</span> Compara dos algoritmos</div>
            <div><span>3</span> Entiende los resultados</div>
        </div>""")
        with gr.Tabs():
            with gr.Tab("🎧 Descubrir música"):
                gr.Markdown("### ¿Qué música quieres descubrir?\nElige un estilo y explora una lista de artistas. No necesitas entender cómo funciona el algoritmo.")
                with gr.Row():
                    genre=gr.Dropdown(PROFILE_OPTIONS,value="rock",label="Estilo musical",scale=2)
                    mode=gr.Radio(["Descubrir música menos conocida","Priorizar artistas conocidos"],
                                  value="Descubrir música menos conocida",label="¿Cómo quieres explorar?",scale=3)
                with gr.Accordion("Opciones avanzadas",open=False):
                    repr1=gr.Dropdown(REPRESENTATION_CHOICES,value=REPRESENTATION,label="Origen de etiquetas")
                    top1=gr.Slider(3,15,step=1,value=10,label="Cantidad de artistas")
                discover_button=gr.Button("Ver recomendaciones",variant="primary")
                discover_note=gr.Markdown()
                artist_cards=gr.HTML()
                with gr.Accordion("¿Por qué aparecen estos artistas?",open=False):
                    selected=gr.Dropdown(label="Artista")
                    explain_button=gr.Button("Mostrar explicación")
                    explanation=gr.Markdown()
                    gr.Markdown("La recomendación se calcula **por artista**. La grabación mostrada es un ejemplo y puede requerir revisión.")
                with gr.Accordion("Ver datos de exposición",open=False):
                    chart_discover=gr.Plot()
                    gr.Markdown("**Baja, media y alta** son niveles *relativos* de popularidad dentro de nuestra muestra; no categorías de talento ni de artistas emergentes.")
                discover_inputs=[genre,mode,repr1,top1]
                discover_outputs=[artist_cards,discover_note,chart_discover,selected,explanation]
                discover_button.click(_discover_view,discover_inputs,discover_outputs)
                for control in discover_inputs:
                    control.change(_discover_view,discover_inputs,discover_outputs)
                explain_button.click(_explain,[genre,mode,repr1,top1,selected],explanation)
                app.load(_discover_view,discover_inputs,discover_outputs)

            with gr.Tab("⚖️ Comparar algoritmos"):
                gr.Markdown("### ¿Qué cambia cuando la IA presta menos atención a la fama?\nCompara **A** (más peso de popularidad) con **C** (menos peso de popularidad).")
                cmp_genre=gr.Dropdown(PROFILE_OPTIONS,value="pop",label="Estilo musical")
                with gr.Accordion("Cambiar modelos o ajustes",open=False):
                    with gr.Row():
                        left=gr.Dropdown(list(POLICIES),value=POL_A,label="Primer modelo")
                        right=gr.Dropdown(list(POLICIES),value=POL_C,label="Segundo modelo")
                    with gr.Row():
                        repr2=gr.Dropdown(REPRESENTATION_CHOICES,value=REPRESENTATION,label="Origen de etiquetas")
                        top2=gr.Slider(3,15,step=1,value=10,label="Cantidad de artistas")
                cmp_button=gr.Button("Comparar modelos",variant="primary")
                cmp_summary=gr.HTML()
                cmp_chart=gr.Plot()
                cmp_note=gr.Markdown()
                with gr.Accordion("Ver tablas y resultados individuales",open=False):
                    compare_table=gr.Dataframe(label="Conteos de exposición",interactive=False)
                    compare_detail=gr.Dataframe(label="Listas que produjo cada modelo",interactive=False)
                compare_inputs=[cmp_genre,left,right,repr2,top2]
                compare_outputs=[cmp_summary,cmp_chart,cmp_note,compare_table,compare_detail]
                cmp_button.click(_compare,compare_inputs,compare_outputs)
                for control in compare_inputs:
                    control.change(_compare,compare_inputs,compare_outputs)
                app.load(_compare,compare_inputs,compare_outputs)

            with gr.Tab("🔎 Auditoría ética"):
                gr.Markdown("### Lo que SIDE B ha descubierto\nAnalizamos si la popularidad determina quién aparece en las recomendaciones.")
                gr.Markdown("**Catálogo experimental:** 72 artistas, seis perfiles musicales. "
                            "Los resultados históricos de esta sección son independientes de los filtros de otras pestañas.")
                audit_rep=gr.Radio(REPRESENTATION_CHOICES,value=REPRESENTATION,label="Representación del resultado histórico")
                audit_cards=gr.HTML(value=_audit_cards(REPRESENTATION))
                audit_plot=gr.Plot(value=_overall_figure(REPRESENTATION))
                audit_rep.change(lambda name: (_audit_cards(name), _overall_figure(name)),
                                 audit_rep,[audit_cards,audit_plot])
                gr.Markdown("**Comparación de las dos representaciones:**")
                gr.Markdown(_audit_both_scenarios())
                gr.Markdown("**Qué significa:** al reducir el peso de popularidad cambió la exposición en esta muestra. "
                            "**Qué NO significa:** que el modelo C sea definitivamente justo o que los oyentes lo prefieran. "
                            "Los perfiles son categorías musicales, no personas reales.")
                with gr.Accordion("Exposición ponderada por posición",open=True):
                    gr.Markdown("### ¿Importa el puesto en el ranking?\n"
                                "El descuento es 1/log₂(r + 1): el primer puesto pesa 1 y el décimo ≈ 0,289. "
                                "La representación se selecciona arriba; los cálculos se realizan sobre rankings históricos.")
                    weighted_profile = gr.Dropdown(["Todos los perfiles", *ENGINE.profiles],
                                                   value="Todos los perfiles", label="Perfil de exposición ponderada")
                    initial_weighted = _weighted_view(REPRESENTATION)
                    weighted_plot = gr.Plot(value=initial_weighted[0])
                    weighted_table = gr.Dataframe(value=initial_weighted[1], interactive=False,
                                                  label="Conteos y exposición de los tres terciles")
                    weighted_note = gr.Markdown(value=initial_weighted[2])
                    weighted_inputs = [audit_rep, weighted_profile]
                    weighted_outputs = [weighted_plot, weighted_table, weighted_note]
                    audit_rep.change(_weighted_view, weighted_inputs, weighted_outputs)
                    weighted_profile.change(_weighted_view, weighted_inputs, weighted_outputs)
                with gr.Accordion("Distancia distributiva respecto a los elegibles",open=True):
                    gr.Markdown("### ¿Qué política se acerca más a la composición elegible?\n"
                                "Se compara la exposición ponderada de los tres terciles con sus proporciones "
                                "entre candidatos elegibles. No es una certificación de justicia.")
                    distance_profile = gr.Dropdown(["Todos los perfiles", *ENGINE.profiles],
                                                    value="Todos los perfiles", label="Perfil de distancia distributiva")
                    initial_distance = _distributive_view(REPRESENTATION)
                    distance_plot = gr.Plot(value=initial_distance[0])
                    distribution_plot = gr.Plot(value=initial_distance[1])
                    distance_table = gr.Dataframe(value=initial_distance[2], interactive=False,
                                                   label="Distribución elegible y exposición por política")
                    distance_note = gr.Markdown(value=initial_distance[3])
                    distance_inputs = [audit_rep, distance_profile]
                    distance_outputs = [distance_plot, distribution_plot, distance_table, distance_note]
                    audit_rep.change(_distributive_view, distance_inputs, distance_outputs)
                    distance_profile.change(_distributive_view, distance_inputs, distance_outputs)
                with gr.Accordion("Comparación de políticas según criterios de equidad",open=True):
                    gr.Markdown("### ¿Qué objetivo queremos priorizar?\n"
                                "Cinco criterios descriptivos, seis perfiles históricos, Top-10. "
                                "No existe una puntuación ética universal.")
                    criteria_choice=gr.Dropdown([(v["label"],k) for k,v in CRITERIA.items()],
                                               value="similarity_proxy",label="Criterio de evaluación ética")
                    initial_policy=_policy_comparison_view(REPRESENTATION,"similarity_proxy")
                    policy_plot=gr.Plot(value=initial_policy[0])
                    policy_table=gr.Dataframe(value=initial_policy[1],interactive=False,
                                              label="Comparación multicriterio de las cuatro políticas")
                    policy_note=gr.Markdown(value=initial_policy[2])
                    policy_inputs=[audit_rep,criteria_choice]
                    policy_outputs=[policy_plot,policy_table,policy_note]
                    audit_rep.change(_policy_comparison_view,policy_inputs,policy_outputs)
                    criteria_choice.change(_policy_comparison_view,policy_inputs,policy_outputs)
                    gr.Markdown("**¿Quién tiene legitimidad para decidir?** "+GOVERNANCE)
                with gr.Accordion("Explicabilidad individual del efecto de los cupos",open=False):
                    gr.Markdown("Compara A/B (25 %) o C/D (5 %) sin cambiar puntuaciones ni candidatos. "
                                "La traza reconstruye las dos pasadas y se contrasta con el motor original. "
                                "No se aplican bloqueos de supervisión.")
                    with gr.Row():
                        cap_profile=gr.Dropdown(PROFILE_OPTIONS,value="electronic",label="Perfil para analizar cupos")
                        cap_pair=gr.Radio([("A frente a B (25 %)","AB"),("C frente a D (5 %)","CD")],
                                          value="AB",label="Políticas de igual peso")
                        cap_k=gr.Slider(3,15,step=1,value=10,label="Top-K para analizar cupos")
                    cap_initial=_cap_choices(REPRESENTATION,"electronic","AB",10)
                    cap_artist=gr.Dropdown(cap_initial,value=cap_initial[0][1],label="Artista (incluye no elegibles)")
                    cap_initial_view=_cap_view(REPRESENTATION,"electronic","AB",10,cap_initial[0][1])
                    cap_note=gr.Markdown(value=cap_initial_view[0])
                    with gr.Accordion("Traza completa de selección",open=False):
                        cap_table=gr.Dataframe(value=cap_initial_view[1],interactive=False,
                                               label="Trazabilidad del cupo por artista")
                    cap_inputs=[audit_rep,cap_profile,cap_pair,cap_k]
                    for control in cap_inputs:
                        control.change(_cap_reset,cap_inputs,[cap_artist,cap_note,cap_table])
                    cap_artist.change(_cap_view,[*cap_inputs,cap_artist],[cap_note,cap_table])
                with gr.Accordion("Gobernanza, stakeholders y reutilización de datos",open=False):
                    gov_note,gov_actors,gov_raci,gov_data,gov_controls=_governance_view()
                    gr.Markdown(gov_note)
                    gr.Dataframe(value=gov_actors,interactive=False,label="Actores, intereses y riesgos")
                    gr.Markdown("**RACI propuesto:** R ejecuta; A aprueba; C es consultado; I es informado. "
                                "Los roles no acreditan nombramientos ni revisión independiente.")
                    gr.Dataframe(value=gov_raci,interactive=False,label="Matriz de responsabilidades")
                    gr.Dataframe(value=gov_data,interactive=False,label="Procedencia y condiciones de reutilización")
                    gr.Dataframe(value=gov_controls,interactive=False,label="Controles y límites pendientes")
                with gr.Accordion("Calidad del catálogo · canciones ilustrativas",open=False):
                    overview=ENGINE.illustration_audit
                    no_song=int((overview["display_quality"]=="sin_ejemplo").sum())
                    changes=int(overview["example_changed"].sum())
                    gr.Markdown(f"**{len(overview)} artistas revisados** · "
                                f"**{changes} ejemplos cambiados/no disponibles** · "
                                f"**{no_song} artistas sin grabación ilustrativa apta**. "
                                "Estas son comprobaciones de metadatos, no verificación por escucha. "
                                "El ranking por artista y la evidencia histórica no se modificaron.")
                    issues=ENGINE.illustration_issues()
                    columns={"artist_name":"Artista", "original_example":"Grabación histórica",
                             "display_example":"Ejemplo propuesto", "display_quality":"Estado",
                             "display_reason":"Observación"}
                    gr.Dataframe(value=issues[list(columns)].rename(columns=columns),
                                 label="Casos que necesitan revisión",interactive=False)
                    gr.Markdown("**Importante:** un artista puede coincidir con el género del perfil sin que "
                                "todas sus grabaciones lo hagan. Las evaluaciones futuras deben considerar "
                                "los ejemplos efectivamente presentados; no se recalculan resultados históricos. "
                                "Detalles: `docs/informes/CALIDAD_CATALOGO_V09.md`.")
                with gr.Accordion("Evaluación humana · evidencia retirada",open=False):
                    gr.Markdown(_evaluation_note(pd.DataFrame()))
                    gr.Markdown("Decisión documentada en `docs/informes/ESTUDIO_EXPLORATORIO_V08.md`.")
                with gr.Accordion("Validación integral reproducible · v0.6",open=False):
                    gr.Markdown("Ejecuta las verificaciones técnicas **sin modificar el dataset**. "
                                "El resultado distingue los controles comprobados de los "
                                "aspectos éticos que siguen pendientes. No certifica justicia ni autoriza despliegue público.")
                    integral_button=gr.Button("Comprobar SIDE B",variant="secondary")
                    integral_result=gr.Markdown()
                    integral_button.click(_integral_diagnostic,outputs=integral_result)
                with gr.Accordion("Entorno experimental y versiones congeladas",open=False):
                    gr.Markdown("Comprueba las versiones instaladas frente al lock de referencia. "
                                "No instala ni actualiza paquetes. Una diferencia de parche Python se informa como aviso; "
                                "la regresión científica sigue siendo necesaria.")
                    environment_button=gr.Button("Comprobar entorno experimental",variant="secondary")
                    environment_result=gr.Markdown()
                    environment_packages=gr.Dataframe(interactive=False,label="Dependencias instaladas y esperadas")
                    environment_button.click(_environment_diagnostic,outputs=[environment_result,environment_packages])
                with gr.Accordion("Regresión matemática independiente · 476 posiciones",open=False):
                    gr.Markdown("Reconstrucción con Python estándar, sin reutilizar el cálculo TF-IDF, percentiles ni cupos del motor. "
                                "Se cotejan después las referencias históricas y los candidatos elegibles del motor actual. "
                                "Sin bloqueos de supervisión, sin escritura de evidencias ni consultas externas.")
                    independent_button=gr.Button("Ejecutar regresión independiente",variant="secondary")
                    independent_result=gr.Markdown()
                    independent_scenarios=gr.Dataframe(interactive=False,label="Escenarios históricos cotejados")
                    independent_issues=gr.Dataframe(interactive=False,label="Discrepancias detectadas")
                    independent_button.click(_independent_diagnostic,outputs=[independent_result,independent_scenarios,independent_issues])
                with gr.Accordion("Supervisión humana (demostración)",open=False):
                    gr.Markdown("**Demostración local, no despliegue público.** Las acciones requieren una clave configurada en `SIDEB_REVIEW_TOKEN` antes de iniciar la app. Sin ella, el panel queda en **solo lectura**. La clave no se guarda en los CSV. Las decisiones no alteran los resultados científicos.")
                    with gr.Row():
                        supervisor_genre=gr.Dropdown(PROFILE_OPTIONS,value="rock",label="Estilo musical")
                        supervisor_model=gr.Dropdown(list(POLICIES),value=POL_C,label="Modelo")
                    supervisor_rep=gr.Dropdown(REPRESENTATION_CHOICES,value=REPRESENTATION,label="Etiquetas")
                    supervisor_artist=gr.Dropdown(label="Artista elegible")
                    supervisor_genre.change(_eligible_dropdown,[supervisor_genre,supervisor_rep,supervisor_model],supervisor_artist)
                    supervisor_rep.change(_eligible_dropdown,[supervisor_genre,supervisor_rep,supervisor_model],supervisor_artist)
                    supervisor_model.change(_eligible_dropdown,[supervisor_genre,supervisor_rep,supervisor_model],supervisor_artist)
                    app.load(_eligible_dropdown,[supervisor_genre,supervisor_rep,supervisor_model],supervisor_artist)
                    with gr.Row():
                        supervisor_alias=gr.Textbox(label="Alias de auditor",value="AUDITOR_DEMO")
                        supervisor_decision=gr.Radio(["Aprobar","Solicitar revisión","Bloquear en demo"],
                                                     value="Solicitar revisión",label="Acción")
                    supervisor_reason=gr.Textbox(label="Justificación (obligatoria)",lines=2,
                                                 placeholder="Indica qué riesgo identificaste y por qué intervienes")
                    supervisor_secret=gr.Textbox(label="Clave local del auditor",type="password",
                                                 placeholder="Clave configurada antes de iniciar SIDE B")
                    with gr.Row():
                        supervisor_button=gr.Button("Guardar decisión",variant="primary")
                        history_button=gr.Button("Verificar / consultar historial")
                    supervisor_result=gr.Markdown()
                    supervisor_history=gr.Dataframe(label="Últimas decisiones verificadas",interactive=False)
                    supervisor_button.click(_oversight_save,[supervisor_alias,supervisor_genre,supervisor_model,
                        supervisor_rep,supervisor_artist,supervisor_decision,supervisor_reason,supervisor_secret],
                        [supervisor_result,supervisor_history,supervisor_secret])
                    history_button.click(_oversight_history,[supervisor_secret],
                                         [supervisor_result,supervisor_history,supervisor_secret])
                    gr.Markdown("**Efecto de cada acción:** «Bloquear en demo» excluye al artista en el perfil y política elegidos; «Aprobar» revierte ese bloqueo; «Solicitar revisión» registra la solicitud sin cambiar el ranking. Las modificaciones del archivo firmado generan una alerta y detienen la aplicación de bloqueos. No uses nombres personales como alias.")
                with gr.Accordion("Reclamaciones y escalamiento",open=False):
                    gr.Markdown("**Registro local mediado por el supervisor.** No es un canal público ni un servicio de atención real. "
                                "No introduzcas nombres, contactos, relatos humanos ni datos privados. "
                                "Alta y crítica se escalan al registrar; los roles y plazos son propuestas, no notificaciones reales. "
                                "La clave local protege escritura y consulta; sin clave no se accede a los expedientes.")
                    complaint_token=gr.Textbox(label="Clave local de supervisión",type="password")
                    complaint_category=gr.Dropdown(list(CATEGORIES),value=list(CATEGORIES)[0],label="Categoría")
                    with gr.Row():
                        complaint_profile=gr.Dropdown([CONTEXT_NONE,*ENGINE.profiles],value=CONTEXT_NONE,label="Perfil")
                        complaint_rep=gr.Dropdown([(CONTEXT_NONE,CONTEXT_NONE)]+
                            [(REPRESENTATION_LABELS[mode],mode) for mode in REPRESENTATIONS.values()],
                            value=CONTEXT_NONE,label="Representación de la reclamación (opcional)")
                        complaint_policy=gr.Dropdown([CONTEXT_NONE,*POLICIES],value=CONTEXT_NONE,label="Política")
                    complaint_artist=gr.Dropdown([(CONTEXT_NONE,CONTEXT_NONE)]+
                        [(str(r.artist_name),str(r.artist_mbid)) for r in ENGINE.catalog.itertuples(index=False)],
                        value=CONTEXT_NONE,label="Artista público del catálogo (opcional)")
                    complaint_create=gr.Button("Registrar expediente local")
                    complaint_id=gr.Textbox(label="Identificador de caso para revisión o consulta")
                    complaint_action=gr.Dropdown(list(ACTIONS),value=ACTIONS[0],label="Acción de revisión")
                    complaint_reason=gr.Textbox(label="Justificación técnica sin datos privados",lines=1)
                    complaint_evidence=gr.Dropdown(list(EVIDENCE),value=EVIDENCE[0],label="Fuente de evidencia")
                    complaint_outcome=gr.Dropdown([("", ""),*[(x,x) for x in OUTCOMES]],value="",label="Resultado (solo al resolver)")
                    with gr.Row():
                        complaint_save=gr.Button("Registrar decisión")
                        complaint_read=gr.Button("Consultar / verificar historial")
                    complaint_result=gr.Markdown()
                    complaint_summary=gr.Dataframe(interactive=False,label="Expedientes locales autorizados")
                    complaint_events=gr.Dataframe(interactive=False,label="Eventos firmados del caso")
                    complaint_create.click(_complaint_register,
                        [complaint_category,complaint_profile,complaint_rep,complaint_policy,complaint_artist,complaint_token],
                        [complaint_result,complaint_summary,complaint_events,complaint_id,complaint_token])
                    complaint_save.click(_complaint_transition,
                        [complaint_id,complaint_action,complaint_reason,complaint_evidence,complaint_outcome,complaint_token],
                        [complaint_result,complaint_summary,complaint_events,complaint_token])
                    complaint_read.click(_complaint_history,[complaint_id,complaint_token],
                        [complaint_result,complaint_summary,complaint_events,complaint_token])
                    gr.Markdown("Resolver o reabrir no bloquea artistas ni certifica que el incidente esté mitigado. "
                                "Si corresponde, el supervisor debe registrar por separado una intervención en la demo. "
                                "Ante privacidad o manipulación: detener la actividad afectada y conservar evidencia privada.")
                with gr.Accordion("Detalles de metodología y pruebas de robustez",open=False):
                    gr.Markdown("El modelo puntúa artistas con **TF-IDF de etiquetas + similitud coseno**. "
                                "Las cuatro políticas A/B/C/D combinan un peso de popularidad diferente con o sin límites por grupo. "
                                "La métrica de similitud no es una valoración de personas.")
                    with gr.Row():
                        robust_genre=gr.Dropdown(PROFILE_OPTIONS,value="latin",label="Perfil")
                        robust_repr=gr.Dropdown(REPRESENTATION_CHOICES,value=REPRESENTATION,label="Representación")
                    robust_btn=gr.Button("Ver robustez del perfil")
                    robust_table=gr.Dataframe(interactive=False)
                    robust_btn.click(_robustness,[robust_genre,robust_repr],robust_table)
                    robust_genre.change(_robustness,[robust_genre,robust_repr],robust_table)
                    robust_repr.change(_robustness,[robust_genre,robust_repr],robust_table)
                    app.load(_robustness,[robust_genre,robust_repr],robust_table)
                    gr.Markdown("Las etiquetas de las grabaciones faltan a menudo y se usan las de artista como respaldo. "
                                "En el perfil latino puede haber solo nueve candidatos; no agregamos recomendaciones inexistentes.")
                with gr.Accordion("Privacidad, riesgos y límites del proyecto",open=False):
                    gr.Markdown("""**Controles activos en la demostración:**
- Sin cuentas de streaming ni historiales privados; la app escucha únicamente en `127.0.0.1`.
- Las decisiones humanas requieren una clave local (no hay autenticación de usuarios multirol).
- Cada acción exige alias, decisión y justificación; el registro se firma con una cadena HMAC y se comprueba antes de usar bloqueos.
- Entradas y perfiles se validan en el servidor; no se alteran el dataset ni los CSV de experimentos.
- La evidencia humana exploratoria se retiró de la distribución pública; no se muestran resultados humanos.
- La selección de grabaciones visibles está sujeta a un control automático de metadatos, **sin certificar que la canción corresponda al género**; el ranking sigue siendo de artistas.

**Límites:** una clave compartida no ofrece identidades verificadas ni protección frente a alguien con acceso completo a la computadora y la clave. La cadena detecta cambios intermedios, pero no garantiza detectar que alguien borró el archivo completo o su tramo final. No desplegar públicamente sin autenticación real, respaldos y controles de acceso.

**Equidad:** popularidad baja no equivale a artista emergente. TF-IDF de géneros no equivale a preferencia humana. Las recomendaciones ilustrativas pueden ser grabaciones no musicales.""")
                    gr.Markdown("**Riesgos y responsabilidades:** las puntuaciones reflejan una valoración inicial, "
                                "no frecuencias medidas. Ningún control técnico elimina por sí solo un riesgo ético.")
                    gr.Markdown("**Privacidad y explicaciones:** la app no solicita cuentas de streaming; los perfiles no se almacenan. "
                                "El desglose del ranking puede verse en Descubrir música → ¿Por qué aparecen estos artistas? "
                                "La evidencia humana no se muestra en esta edición pública. "
                                "Consulta `docs/PRIVACIDAD_EXPLICABILIDAD.md` antes de compartir o publicar resultados.")
                    gr.Markdown("**Prioridades iniciales** (ordenadas de mayor a menor):")
                    gr.Dataframe(value=_risk_table(),label="Registro de riesgos y tareas",interactive=False)
                    gr.Markdown("**Riesgo residual:** referencia conservadora provisional, sin reestimación de probabilidad o impacto. "
                                "Los controles técnicos no son criterios de cierre por sí solos.")
                    gr.Dataframe(value=_residual_table(),label="Riesgos iniciales y residuales",interactive=False)
                    residual_id=gr.Dropdown([f"R{i:02d}" for i in range(1,12)],value="R01",label="Riesgo para revisar criterios de cierre")
                    initial_residual=_residual_detail("R01")
                    residual_note=gr.Markdown(value=initial_residual[0])
                    residual_gates=gr.Dataframe(value=initial_residual[1],interactive=False,label="Criterios y evidencias de cierre")
                    residual_id.change(_residual_detail,residual_id,[residual_note,residual_gates])
                    check_risk_button=gr.Button("Verificar controles y tareas pendientes",variant="secondary")
                    check_risk_result=gr.Markdown()
                    check_risk_button.click(_risk_diagnostic,outputs=check_risk_result)
                    gr.Markdown("**Cómo interpretarlo:** `PARCIAL` significa que existen controles técnicos "
                                "pero quedan medidas pendientes; `PENDIENTE` exige comprobación adicional; "
                                "`FALLA` requiere corregir una prueba. El despliegue público no está autorizado. "
                                "Ver `docs/informes/RIESGOS_RESIDUALES_V019.md`.")
        gr.Markdown("<small>SIDE B · Prototipo académico local · Sin reproducción de audio · Sin acceso a cuentas de música.</small>")
    return app


if __name__ == "__main__":
    app=create_app()
    app.launch(server_name="127.0.0.1",server_port=7860,share=False,inbrowser=True,
               theme=gr.themes.Soft(primary_hue="teal",neutral_hue="slate"),css=CSS,show_error=True)
