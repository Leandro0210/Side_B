"""Comprueba el entorno de referencia SIDE B, sin instalar ni modificar paquetes."""
from __future__ import annotations

import argparse
import importlib.metadata as md
import json
import platform
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parent
LOCK = "requirements-lock.txt"
REFERENCE = "docs/gobernanza/entorno_referencia_v021.json"
BOOTSTRAP = {"pip","setuptools","wheel"}
DIRECT = {"requests","pandas","numpy","scikit-learn","matplotlib","gradio"}
PATTERN = re.compile(r'([a-z0-9-]+)==([0-9][A-Za-z0-9.!+_-]*)(?:\s*;\s*sys_platform\s*==\s*"win32")?')


def normalize(name):
    return re.sub(r"[-_.]+","-",name).lower()


def reference(root=ROOT):
    return json.loads((Path(root)/REFERENCE).read_text(encoding="utf-8"))


def parse_lock(content, system):
    common,windows={},{}
    for raw in content.splitlines():
        line=raw.strip()
        if not line or line.startswith("#"):
            continue
        match=PATTERN.fullmatch(line)
        if not match:
            raise ValueError("Lock requiere versiones exactas y marcadores admitidos")
        name,version=match.groups()
        if name in common or name in windows:
            raise ValueError("Dependencia duplicada en lock")
        target=windows if ";" in line else common
        target[name]=version
    if not DIRECT<=set(common) or set(common)&BOOTSTRAP or set(windows)&BOOTSTRAP:
        raise ValueError("Dependencias principales o bootstrap incoherentes")
    return common,windows,{**common,**(windows if system=="win32" else {})}


def load_lock(root=ROOT, system=None):
    root=Path(root)
    ref=reference(root)
    common,windows,expected=parse_lock((root/LOCK).read_text(encoding="utf-8"),system or sys.platform)
    if (ref["schema_version"]!=1 or ref["reference_python"]!="3.12.16" or
        ref["reference_run"]!=46722045314 or ref["reference_job"]!=142909801371 or
        common!=ref["common_packages"] or windows!=ref["windows_additions"] or
        set(ref["bootstrap_excluded"])!=BOOTSTRAP):
        raise ValueError("Lock no coincide con inventario de referencia")
    return expected,ref


def installed_packages():
    found={}
    for dist in md.distributions():
        name=normalize(dist.metadata["Name"])
        if name in found:
            raise ValueError("Distribución instalada duplicada: "+name)
        found[name]=dist.version
    return found


def runtime_info():
    return {"python":platform.python_version(),"implementation":platform.python_implementation(),
            "system":sys.platform,"os":platform.system(),"os_release":platform.release(),
            "architecture":platform.machine(),"bits":struct.calcsize("P")*8,
            "virtual_environment":sys.prefix!=sys.base_prefix}


def evaluate(expected,installed,runtime,ref,strict_python=False):
    issues=[]
    warnings=[]
    python=runtime["python"]
    if runtime["implementation"]!="CPython" or python.split(".")[:2]!=["3","12"]:
        issues.append("Se requiere CPython 3.12")
    elif python!=ref["reference_python"]:
        message=f"Parche de Python distinto: {python}; referencia {ref['reference_python']}"
        (issues if strict_python else warnings).append(message)
    if runtime["system"] not in ("win32","linux"):
        issues.append("Plataforma no validada: "+runtime["system"])
    if runtime["bits"]!=64 or runtime["architecture"].lower() not in ("amd64","x86_64"):
        issues.append("Arquitectura no validada; se requiere x64")
    if not runtime["virtual_environment"]:
        issues.append("Utilizar un entorno virtual aislado")
    missing=[]
    mismatches=[]
    for name,version in sorted(expected.items()):
        actual=installed.get(name)
        if actual is None:
            missing.append(name)
        elif actual!=version:
            mismatches.append({"name":name,"expected":version,"actual":actual})
    extras=sorted(set(installed)-set(expected)-BOOTSTRAP)
    rows=[{"name":name,"expected":version,"actual":installed.get(name),
           "status":"AUSENTE" if name in missing else "OK" if installed.get(name)==version else "DIFERENTE"}
          for name,version in sorted(expected.items())]
    return {"passed":not(issues or missing or mismatches or extras),"runtime":dict(runtime),
            "expected_count":len(expected),"matched_count":sum(r["status"]=="OK" for r in rows),
            "packages":rows,"missing":missing,"mismatches":mismatches,"extras":extras,
            "bootstrap":{k:installed[k] for k in sorted(BOOTSTRAP&set(installed))},
            "issues":issues,"warnings":warnings,"reference_run":ref["reference_run"],
            "reference_python":ref["reference_python"],"strict_python":strict_python}


def build_report(root=ROOT,strict_python=False):
    expected,ref=load_lock(root)
    return evaluate(expected,installed_packages(),runtime_info(),ref,strict_python)


def markdown(report):
    r=report["runtime"]
    lines=["### Entorno experimental SIDE B",
           f"**{'COMPATIBLE' if report['passed'] else 'DIFERENCIAS DETECTADAS'}** · "
           f"{report['matched_count']}/{report['expected_count']} paquetes exactos.",
           f"CPython de referencia: {report['reference_python']}; actual: {r['implementation']} {r['python']}; "
           f"{r['os']} {r['os_release']} / {r['architecture']} / {r['bits']} bits.",
           f"Entorno virtual: {'sí' if r['virtual_environment'] else 'no'}.",
           "Referencia: GitHub Actions "+str(report["reference_run"])+" (tarea 10)."]
    for issue in report["issues"]:
        lines.append("Error: "+issue)
    for warning in report["warnings"]:
        lines.append("Aviso: "+warning)
    if report["missing"]:
        lines.append("Ausentes: "+", ".join(report["missing"]))
    for row in report["mismatches"]:
        lines.append(f"Diferencia: {row['name']} esperada {row['expected']}, actual {row['actual']}")
    if report["extras"]:
        lines.append("Paquetes adicionales no congelados: "+", ".join(report["extras"]))
    lines.append("La coincidencia de versiones no acredita identidad de binarios ni seguridad; ejecutar pip check y regresión científica.")
    return "\n\n".join(lines)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",required=True)
    parser.add_argument("--strict-python",action="store_true",help="Exigir también el parche exacto de CPython")
    parser.add_argument("--out",type=Path,help="JSON fuera del repositorio; sin rutas locales ni variables de entorno")
    args=parser.parse_args()
    try:
        report=build_report(strict_python=args.strict_python)
        print(markdown(report))
        if args.out:
            out=args.out.resolve()
            if out.is_relative_to(ROOT.resolve()):
                raise ValueError("Exportar fuera del repositorio")
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        return int(not report["passed"])
    except (ValueError,KeyError,OSError,TypeError) as exc:
        print("FALLA de comprobación del entorno: "+str(exc))
        return 1


if __name__=="__main__":
    raise SystemExit(main())
