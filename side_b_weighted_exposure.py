"""Exposición logarítmica de rankings históricos SIDE B, sin cambiar recomendaciones."""
from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = "data/robustez_v0_2/robustness_recommendations.csv"
PROFILES = ("electronic", "hip hop", "indie rock", "latin", "pop", "rock")
REPRESENTATIONS = ("original_con_muestreo", "solo_etiquetas_artista")
POLICIES = ("A_pop25_sin_tope", "B_pop25_con_tope", "C_pop05_sin_tope", "D_pop05_con_tope")
GROUPS = ("low_observed", "medium_observed", "high_observed")
OUTPUT = "data/exposicion_ponderada_v013"
FILES = ("exposure_by_profile.csv", "exposure_overall.csv")
NUMERIC = ("count_share", "weight_sum", "total_weight", "exposure_share")


def position_weight(rank: int) -> float:
    """Descuento de atención supuesto: 1/log2(rank+1), con posiciones desde 1."""
    if isinstance(rank, bool) or not isinstance(rank, int) or rank < 1:
        raise ValueError("La posición debe ser un entero positivo")
    return 1.0 / math.log2(rank + 1)


def summarize(ranking: list[dict]) -> list[dict]:
    """Distribución por tercil; suma de pesos y proporciones normalizadas."""
    if not ranking:
        raise ValueError("Ranking vacío")
    if any(r["group"] not in GROUPS for r in ranking):
        raise ValueError("Grupo de popularidad no reconocido")
    weighted = [(r["group"], position_weight(int(r["position"]))) for r in ranking]
    total_weight = math.fsum(w for _, w in weighted)
    result = []
    for group in GROUPS:
        n = sum(g == group for g, _ in weighted)
        weight = math.fsum(w for g, w in weighted if g == group)
        result.append({"group": group, "positions": n, "total_positions": len(ranking),
                       "count_share": n / len(ranking), "weight_sum": weight,
                       "total_weight": total_weight, "exposure_share": weight / total_weight})
    return result


def read_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def calculate(root: Path = ROOT) -> tuple[list[dict], list[dict]]:
    """48 escenarios; el peso se reinicia en cada consulta; agregado por suma de pesos."""
    rows = read_rows(Path(root) / SOURCE)
    scenarios = defaultdict(list)
    for row in rows:
        key = (row["representation"], row["profile"], row["policy"])
        scenarios[key].append(row)
    expected = {(rep, profile, policy) for rep in REPRESENTATIONS
                for profile in PROFILES for policy in POLICIES}
    if set(scenarios) != expected or len(rows) != 476:
        raise ValueError("El archivo histórico no coincide con los 48 escenarios y 476 posiciones")
    by_profile = []
    combined = defaultdict(list)
    for (rep, profile, policy), ranked in sorted(scenarios.items()):
        n = 9 if rep == "solo_etiquetas_artista" and profile == "latin" else 10
        if sorted(int(r["position"]) for r in ranked) != list(range(1, n+1)):
            raise ValueError("Posiciones ausentes o repetidas en un escenario")
        if len({r["artist_mbid"] for r in ranked}) != n:
            raise ValueError("Artista repetido en un escenario")
        for m in summarize(ranked):
            by_profile.append(dict(representation=rep, profile=profile, policy=policy, **m))
        combined[rep, policy].extend(ranked)
    overall = [dict(representation=rep, policy=policy, **m)
               for (rep, policy), ranked in sorted(combined.items()) for m in summarize(ranked)]
    return by_profile, overall


def validate_historical(root: Path, by_profile: list[dict], overall: list[dict]) -> None:
    """Contraste con conteos y exposición por perfil previamente publicados."""
    profile_rows = read_rows(root / "data/robustez_v0_2/robustness_by_profile.csv")
    overall_rows = read_rows(root / "data/robustez_v0_2/robustness_overall.csv")
    profiles = {(r["representation"], r["profile"], r["policy"]): r for r in profile_rows}
    totals = {(r["representation"], r["policy"]): r for r in overall_rows}
    if len(profile_rows) != 48 or len(profiles) != 48 or len(overall_rows) != 8 or len(totals) != 8:
        raise ValueError("Referencias históricas incompletas o duplicadas")
    for row in by_profile:
        ref = profiles[row["representation"], row["profile"], row["policy"]]
        g = row["group"]
        if row["positions"] != int(ref["topk_" + g]) or row["total_positions"] != int(ref["recommended_n"]):
            raise ValueError("Conteos por perfil no coinciden")
        if not math.isclose(row["exposure_share"], float(ref["discounted_exposure_share_" + g]),
                            rel_tol=0, abs_tol=0.000001):
            raise ValueError("Exposición por perfil no coincide")
    for row in overall:
        ref = totals[row["representation"], row["policy"]]
        if row["positions"] != int(ref["positions_" + row["group"]]) or row["total_positions"] != int(ref["total_positions"]):
            raise ValueError("Conteos agregados no coinciden")


def export(root: Path, tables: tuple[list[dict], list[dict]]) -> None:
    folder = root / OUTPUT
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows in zip(FILES, tables):
        with (folder / name).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow({k: f"{v:.9f}" if k in NUMERIC else v for k, v in row.items()})


def check_exports(root: Path, tables: tuple[list[dict], list[dict]]) -> None:
    for name, rows in zip(FILES, tables):
        saved = read_rows(root / OUTPUT / name)
        if len(saved) != len(rows):
            raise ValueError(f"Cantidad de filas incorrecta: {name}")
        for actual, expected in zip(saved, rows):
            if set(actual) != set(expected):
                raise ValueError(f"Columnas incorrectas: {name}")
            for key, value in expected.items():
                if key in NUMERIC:
                    if not math.isclose(float(actual[key]), value, rel_tol=0, abs_tol=1e-8):
                        raise ValueError(f"Métrica no reproducible: {name}, {key}")
                elif actual[key] != str(value):
                    raise ValueError(f"Fila no reproducible: {name}, {key}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="Generar CSV derivados")
    mode.add_argument("--check", action="store_true", help="Comprobar CSV sin modificarlos")
    args = parser.parse_args()
    tables = calculate(ROOT)
    validate_historical(ROOT, *tables)
    if args.write:
        export(ROOT, tables)
    check_exports(ROOT, tables)
    for row in tables[1]:
        if row["group"] == "high_observed":
            print(f"{row['representation']} {row['policy'][0]}: "
                  f"{row['positions']}/{row['total_positions']}; "
                  f"ponderada={row['exposure_share']:.2%}")
    print("48 escenarios y 476 posiciones verificados; 144 filas por perfil y 24 agregadas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
