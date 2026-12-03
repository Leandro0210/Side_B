# SIDE B — Entorno experimental reproducible (v0.21)

## Referencia verificada

Registro de instalación del [trabajo Linux exitoso de la tarea 10](https://github.com/Leandro0210/Side_B/actions/runs/46722045314), job 142909801371, commit fc9439acf8f05bb1983a291a5bb9a7087053570c. El log registra CPython 3.12.16, Ubuntu 26.04.1, x64, y 67 distribuciones instaladas. El inventario [entorno_referencia_v021.json](../gobernanza/entorno_referencia_v021.json) conserva esas versiones exactas. No representa necesariamente el entorno de la extracción histórica ni el inventario del Windows del autor.

| Paquete principal | Versión de referencia |
|---|---|
| gradio | 6.32.0 |
| matplotlib | 3.11.2 |
| numpy | 2.5.5 |
| pandas | 2.3.3 |
| requests | 2.34.2 |
| scikit-learn | 1.9.1 |
| scipy | 1.18.1 |

`requirements-lock.txt` fija todas las distribuciones registradas y agrega `colorama==0.4.6 ; sys_platform == "win32"` como extensión de plataforma (fuente: [PyPI](https://pypi.org/project/colorama/0.4.6/)). Esta extensión requiere nueva comprobación en Windows; no se atribuye al log Linux. El instalador resuelve dependencias con versiones fijadas; el diagnóstico rechaza paquetes adicionales no congelados, faltantes o versiones distintas. Pip, setuptools y wheel son herramientas de bootstrap: se registran si están instaladas, pero no se fijan como dependencias de la aplicación.

## Instalar sin destruir el entorno anterior

Windows / Git Bash, desde raíz, crear un entorno nuevo fuera del repositorio:

```bash
py -3.12 -m venv ../side_b_venv_v021
../side_b_venv_v021/Scripts/python.exe -m pip install -r requirements-lock.txt
../side_b_venv_v021/Scripts/python.exe -m pip check
../side_b_venv_v021/Scripts/python.exe side_b_environment.py --check --out ../side_b_entorno_v021.json
../side_b_venv_v021/Scripts/python.exe side_b_independent_regression.py --check
../side_b_venv_v021/Scripts/python.exe -m unittest discover -s tests -v
../side_b_venv_v021/Scripts/python.exe app_gradio.py
```

Linux x64 con CPython 3.12:

```bash
python3.12 -m venv ../side_b_venv_v021
../side_b_venv_v021/bin/python -m pip install -r requirements-lock.txt
../side_b_venv_v021/bin/python -m pip check
../side_b_venv_v021/bin/python side_b_environment.py --check
../side_b_venv_v021/bin/python side_b_independent_regression.py --check
../side_b_venv_v021/bin/python -m unittest discover -s tests -v
```

El comando normal tolera un parche diferente de CPython 3.12 con aviso; `--strict-python` exige 3.12.16. No actualizar Python ni dependencias en el entorno anterior sin validación. GitHub Actions usa un venv limpio en Ubuntu 26.04 x64 con CPython 3.12.16 y Windows 2025 x64 con CPython 3.12.10. La [primera ejecución](https://github.com/Leandro0210/Side_B/actions/runs/46731745741) aprobó Linux, pero el runner Windows no ofrecía 3.12.16; por ello se fija 3.12.10, parche comprobado localmente por el autor en Windows 11 (68/68 dependencias, pip check correcto, 476/476 posiciones, 48/48 escenarios, 992 cotejos y 164 pruebas con una omitida). Ambos trabajos verifican explícitamente el parche de su matriz, ejecutan pip check y todas las auditorías; Linux usa además el modo estricto respecto a la referencia histórica y Windows registra el aviso de diferencia sin modificar el lock. Se conserva un snapshot JSON por plataforma. La [ejecución corregida 46740789679](https://github.com/Leandro0210/Side_B/actions/runs/46740789679) aprobó ambas plataformas. La [ejecución de v0.22](https://github.com/Leandro0210/Side_B/actions/runs/46745637759) volvió a aprobarlas.

## Alcance y límites

El lock fija versiones de paquetes, no hashes de ruedas, bibliotecas nativas, sistema operativo exacto, repositorio de paquetes ni versiones de bootstrap. No es una reproducción bit a bit ni certificación de seguridad. El diagnóstico no consulta red ni instala software; la exportación incluye plataforma y versiones, sin rutas locales, variables de entorno ni claves. El JSON se guarda fuera del repositorio; revisar antes de compartir si contiene nombres de paquetes adicionales privados. Se exige la regresión de 476 puestos, 48 escenarios y 992 eventos elegibles y las comprobaciones anteriores. Si una versión no está disponible o surge una incompatibilidad, no actualizar silenciosamente: documentar y validar un cambio de lock con todas las pruebas. Los resultados históricos y el motor no se modifican.
