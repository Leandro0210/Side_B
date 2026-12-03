# SIDE B — Auditoría ética de un recomendador musical

Proyecto final de **Aspectos Éticos y Sociales de la Inteligencia Artificial** · Ingeniería en Inteligencia Artificial · Universidad Católica Boliviana «San Pablo», sede Santa Cruz.

**Versión de entrega académica local.** SIDE B estudia cómo el peso de la popularidad y los cupos modifican la exposición de artistas en un ranking musical. La aplicación recomienda artistas y presenta grabaciones ilustrativas; no reproduce audio, aprende preferencias individuales ni certifica equidad.

> La rama vigente de trabajo es `master`. La entrega académica no equivale a autorización de despliegue público, publicación editorial ni reutilización comercial. No distribuir versiones anteriores o evidencia humana retirada; la revisión de acceso e historial permanece pendiente. Consultar el [aviso de reutilización](docs/gobernanza/AVISO_REUTILIZACION.md).

## 1. Entregables

| Recurso | Acceso |
|---|---|
| Manuscrito académico | [PDF vigente sin resultados humanos](docs/manuscrito/SIDE_B_Articulo_Cientifico_Revista_3i.pdf) · [alcance editorial](docs/manuscrito/README.md) |
| Resumen final de entrega | [Cierre académico y evidencias](docs/ENTREGA_ACADEMICA.md) |
| Dataset fijo | [576 grabaciones y 72 artistas](data/dataset_v1/side_b_dataset.csv) · [diccionario](docs/DICCIONARIO_DATOS.md) |
| Método y resultados | [Modelo](docs/guias/MODELO.md) · [Ablación](data/auditoria_v0_1/ablation_overall.csv) · [Robustez](data/robustez_v0_2/robustness_overall.csv) |
| Auditoría ética | [Índice de evidencias](docs/INDICE.md) · [Riesgos residuales](docs/informes/RIESGOS_RESIDUALES_V019.md) |
| Reproducibilidad | [Entorno congelado](docs/informes/ENTORNO_REPRODUCIBLE_V021.md) · [CI](https://github.com/Leandro0210/Side_B/actions) |

## 2. Instalar y ejecutar

Requisitos: Git, CPython 3.12 x64, navegador y conexión para instalar dependencias. No se requieren credenciales ni nuevas consultas a APIs para la demostración. Plataformas comprobadas: Windows (Python 3.12.10) y Ubuntu (3.12.16).

Desde una copia de trabajo autorizada del árbol vigente, en Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe side_b_environment.py --check
.\.venv\Scripts\python.exe app_gradio.py
```

En Linux:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python -m pip check
.venv/bin/python side_b_environment.py --check --strict-python
.venv/bin/python app_gradio.py
```

Abrir **http://127.0.0.1:7860**. Detener con Ctrl+C. En Windows, `INICIAR_SIDE_B.bat` también comprueba el entorno antes de arrancar; usa `../side_b_venv_v021` si existe y, en otro caso, `.venv`. No instala paquetes automáticamente.

El lock fija 67 distribuciones en Linux y 68 en Windows. No fija binarios, bibliotecas del sistema ni pip. Si el parche CPython 3.12 difiere, el modo normal avisa; `--strict-python` exige 3.12.16. macOS no está validado. No usar `requirements.txt` (rangos generales) para reproducir la entrega. En una nueva copia Git conservar los finales de línea históricos (`core.autocrlf=false`); no modificar CSV para corregir discrepancias de hashes.

## 3. Recorrido de la aplicación

- **Descubrir música:** seleccionar un perfil; revisar artistas, grabaciones de ejemplo y explicación de sus puntuaciones. Las decisiones locales de supervisión pueden afectar la demo, no las evidencias científicas.
- **Comparar algoritmos:** contrastar A/C y también B/D, con selección de representación y Top-K. La comparación experimental no aplica bloqueos de supervisión.
- **Auditoría ética:** consultar calidad del catálogo, resultados de robustez, exposición ponderada, proporcionalidad, explicabilidad de cupos, gobernanza, privacidad, riesgos, regresión independiente, entorno y controles locales de supervisión/reclamaciones.

La representación predeterminada reproduce el artículo (artista + etiqueta de muestreo). No confundirla con la alternativa de etiquetas exclusivas del artista. La segunda tiene nueve candidatos latinos elegibles, sin relleno artificial.

## 4. Experimento y hallazgos

Se utilizan 72 artistas, 576 grabaciones y seis perfiles. TF-IDF de etiquetas y similitud coseno se combinan con el percentil observado de popularidad:

`score = (1 - w) × similitud + w × percentil`

| Política | Peso de popularidad | Cupo por tercil |
|---|---:|---|
| A | 25 % | No |
| B | 25 % | Sí |
| C | 5 % | No |
| D | 5 % | Sí |

El cupo inicial es techo(K/3), con recuperación determinista cuando faltan candidatos para completar los puestos posibles. Los terciles son relativos a la muestra, no categorías de éxito global, talento o grupos protegidos.

Resultados originales (60 puestos por política, seis consultas):

| Política | Bajo / medio / alto | Exposición ponderada alta | Distancia distributiva media | Artistas distintos | Similitud proxy |
|---|---:|---:|---:|---:|---:|
| A | 14 / 10 / 36 | 61,00 % | 0,259 | 41 | 0,310430 |
| B | 19 / 20 / 21 | 43,12 % | 0,081 | 46 | 0,325951 |
| C | 24 / 18 / 18 | 26,21 % | 0,200 | 45 | 0,339983 |
| D | 22 / 20 / 18 | 26,04 % | 0,170 | 45 | 0,335616 |

A asigna 36/60 puestos al tercil alto (60 %) y C 18/60 (30 %): reducción descriptiva de 30 puntos porcentuales. En la representación alternativa son 34/59 y 18/59, respectivamente. B minimiza distancia respecto a la distribución elegible y maximiza variedad; C maximiza similitud textual; el mínimo de exposición ponderada alta es D en la original y C en la alternativa. No hay una política universalmente más justa. Los pesos por posición (1/log₂(r+1)) son hipotéticos, no atención observada.

Fuentes: [robustez](data/robustez_v0_2/robustness_overall.csv), [exposición ponderada](docs/informes/EXPOSICION_PONDERADA_V013.md), [distancia distributiva](docs/informes/DISTANCIA_DISTRIBUTIVA_V014.md) y [comparación multicriterio](docs/informes/COMPARACION_ETICA_V015.md).

## 5. Verificación de la entrega

Desde la raíz, con el entorno congelado activo, ejecutar:

```bash
python -m pip check
python side_b_environment.py --check
python verificar_evidencias.py
python -m unittest discover -s tests -v
python validar_integral_side_b.py
python side_b_catalog_quality.py
python side_b_risk_register.py
python side_b_ethics_closure.py
python side_b_rubric_review.py
python side_b_weighted_exposure.py --check
python side_b_distributive_distance.py --check
python side_b_policy_comparison.py --check
python side_b_cap_explanation.py --check
python side_b_governance.py --check
python side_b_complaints.py --check
python side_b_residual_risks.py --check
python side_b_independent_regression.py --check
python validacion_humana_side_b.py check
python generar_figuras_paper.py --check
```

En PowerShell se puede sustituir `python` por `.\.venv\Scripts\python.exe`; en Git Bash usar la ruta correspondiente al entorno. Las comprobaciones no necesitan nuevos datos ni participantes. No usar los comandos de recolección o regeneración de experimentos para verificar la entrega.

Última base validada antes del cierre documental: commit `0044dbd`, [CI Windows/Linux exitoso](https://github.com/Leandro0210/Side_B/actions/runs/46745637759); local: 175 pruebas ejecutadas (174 aprobadas, una omitida por ausencia de archivo opcional), 476/476 puestos, 48/48 escenarios, 992 cotejos de elegibilidad y cero discrepancias. Gradio inició en localhost; no se acredita prueba visual integral. Los cambios de cierre se comprueban con el CI del commit vigente.

## 6. Límites éticos y de distribución

- No se presentan resultados humanos. El protocolo futuro distingue NE, omisiones y denominadores, y solo se verifica con ejemplos sintéticos. No recuperar relatos retirados ni iniciar un estudio sin autorización verificable.
- 499/576 grabaciones carecen de etiquetas propias de género, 311/576 de popularidad individual y 78/576 de duración. Los metadatos no verifican audio. La muestra no representa toda la industria ni el gusto boliviano.
- Hay 11 riesgos abiertos, cinco de prioridad alta y 22 criterios residuales pendientes. Las prioridades son estimaciones conservadoras, no probabilidades empíricas.
- El token local `SIDEB_REVIEW_TOKEN` (16+ caracteres) habilita operaciones protegidas de supervisión. Las bitácoras HMAC no prueban que nunca se truncó o eliminó un registro; falta seguridad de producción. No incluir claves ni expedientes en Git.
- La gobernanza y RACI son propuestas; no acreditan participación real ni autorización comercial. Los datos combinan fuentes con distintas condiciones de reutilización.
- La retirada de evidencia del árbol vigente no borra ramas ni commits históricos. No divulgar enlaces al historial o versiones antiguas; revisar restricciones de acceso, custodia y copias con el responsable académico.
- El PDF vigente conserva el análisis computacional anterior. Las mejoras posteriores están documentadas en el repositorio, no integradas todavía en ese manuscrito. No se declara envío editorial completo ni se atribuye una nota oficial.

Consulta [privacidad](docs/PRIVACIDAD_EXPLICABILIDAD.md), [aviso de reutilización](docs/gobernanza/AVISO_REUTILIZACION.md) y [cierre académico](docs/ENTREGA_ACADEMICA.md).
