"""Distancia de variación total entre exposición y composición elegible histórica."""
from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

from side_b_weighted_exposure import (
    ROOT, GROUPS, PROFILES, REPRESENTATIONS, POLICIES, read_rows,
    calculate as calculate_exposure, validate_historical,
)

OUTPUT = "data/distancia_distributiva_v014"
FILES = ("distance_by_profile.csv", "distance_overall.csv")
ELIGIBLE_SOURCE = "data/robustez_v0_2/robustness_by_profile.csv"


def total_variation(exposure, eligible) -> float:
    """Distancia entre dos distribuciones de probabilidad de tres terciles."""
    e, p = tuple(exposure), tuple(eligible)
    for vector in (e, p):
        if (len(vector) != len(GROUPS) or
                any(not math.isfinite(v) or not 0 <= v <= 1 for v in vector) or
                not math.isclose(math.fsum(vector), 1, rel_tol=0, abs_tol=1e-8)):
            raise ValueError("Distribución inválida: tres proporciones normalizadas")
    return min(1.0, math.fsum(abs(a-b) for a,b in zip(e,p)) / 2)


def scenario_key(row):
    return row["representation"], row["profile"], row["policy"]


def calculate(root: Path = ROOT) -> tuple[list[dict], list[dict]]:
    """Calcula por consulta; el agregado es la media no ponderada de seis distancias."""
    root = Path(root)
    exposure, exposure_overall = calculate_exposure(root)
    validate_historical(root, exposure, exposure_overall)
    historical = read_rows(root / ELIGIBLE_SOURCE)
    lookup = {scenario_key(r): r for r in historical}
    expected = {(r,p,m) for r in REPRESENTATIONS for p in PROFILES for m in POLICIES}
    if len(historical) != 48 or set(lookup) != expected:
        raise ValueError("Referencias elegibles incompletas o duplicadas")
    exposure_map = defaultdict(dict)
    for row in exposure:
        exposure_map[scenario_key(row)][row["group"]] = row
    if set(exposure_map) != expected:
        raise ValueError("Escenarios de exposición incompletos")
    pools = {}
    by_profile = []
    combined = defaultdict(list)
    for rep, profile, policy in sorted(expected):
        ref = lookup[rep, profile, policy]
        total = int(ref["eligible_total"])
        counts = tuple(int(ref["eligible_"+g]) for g in GROUPS)
        n = int(ref["recommended_n"])
        if total < 1 or any(c < 0 for c in counts) or sum(counts) != total:
            raise ValueError("Conteos elegibles inválidos")
        previous = pools.setdefault((rep,profile), (total, counts))
        if previous != (total, counts):
            raise ValueError("Las políticas deben compartir la composición elegible")
        if n != min(10, total):
            raise ValueError("Denominador de ranking no coincide con elegibilidad")
        erows = exposure_map[rep, profile, policy]
        if set(erows) != set(GROUPS):
            raise ValueError("Terciles de exposición incompletos")
        row = dict(representation=rep, profile=profile, policy=policy,
                   eligible_total=total, total_positions=n)
        for g, count in zip(GROUPS, counts):
            x = erows[g]
            if x["total_positions"] != n or not 0 <= x["positions"] <= count:
                raise ValueError("Puestos incompatibles con candidatos elegibles")
            row["eligible_"+g] = count
            row["eligible_share_"+g] = count/total
            if not math.isclose(count/total, float(ref["eligible_share_"+g]), rel_tol=0, abs_tol=1e-6):
                raise ValueError("Proporción elegible histórica incoherente")
            row["exposure_share_"+g] = x["exposure_share"]
        row["distance"] = total_variation(
            (row["exposure_share_"+g] for g in GROUPS),
            (row["eligible_share_"+g] for g in GROUPS))
        by_profile.append(row)
        combined[rep,policy].append(row)
    overall = []
    for (rep,policy), rows in sorted(combined.items()):
        if len(rows) != len(PROFILES):
            raise ValueError("Faltan perfiles para el promedio")
        result = dict(representation=rep, policy=policy, profiles=len(rows))
        for g in GROUPS:
            for prefix in ("eligible_share_", "exposure_share_"):
                name = prefix+g
                result[name] = math.fsum(r[name] for r in rows)/len(rows)
        result["mean_distance"] = math.fsum(r["distance"] for r in rows)/len(rows)
        overall.append(result)
    return by_profile, overall


def is_numeric(key):
    return "_share_" in key or key.endswith("distance")


def export(root, tables):
    out = root / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in zip(FILES,tables):
        with (out/name).open("w",encoding="utf-8",newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow({k:f"{v:.9f}" if is_numeric(k) else v for k,v in row.items()})


def check_exports(root, tables):
    for name, rows in zip(FILES,tables):
        saved = read_rows(root/OUTPUT/name)
        if len(saved) != len(rows):
            raise ValueError(f"Cantidad de filas incorrecta: {name}")
        for actual, expected in zip(saved,rows):
            if set(actual) != set(expected):
                raise ValueError(f"Columnas incorrectas: {name}")
            for k,v in expected.items():
                if is_numeric(k):
                    if not math.isclose(float(actual[k]),v,rel_tol=0,abs_tol=1e-8):
                        raise ValueError(f"Métrica no reproducible: {name}, {k}")
                elif actual[k] != str(v):
                    raise ValueError(f"Fila no reproducible: {name}, {k}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write",action="store_true")
    mode.add_argument("--check",action="store_true")
    args = parser.parse_args()
    tables = calculate(ROOT)
    if args.write:
        export(ROOT,tables)
    check_exports(ROOT,tables)
    for row in tables[1]:
        print(f"{row['representation']} {row['policy'][0]}: D={row['mean_distance']:.6f}")
    print("48 distancias por perfil y 8 medias verificadas; los seis perfiles pesan igual.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
