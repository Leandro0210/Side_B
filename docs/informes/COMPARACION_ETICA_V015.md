# SIDE B — Comparación ética multicriterio (v0.15)

## Alcance y resultados

Se integran las evidencias históricas de robustez y las métricas reproducidas de las tareas 3 y 4. Se comparan cuatro políticas por representación, sobre seis perfiles y Top-10 (59 puestos en el modo alternativo). No se aplican bloqueos de supervisión. La similitud es la media proxy publicada, contrastada con las puntuaciones redondeadas de los rankings; la diversidad cuenta identificadores de artista únicos. La distancia es la media de las seis distancias, mientras la exposición alta se obtiene del agregado por suma de pesos. No mezclar ambas formas de agregación.

| Representación | Política | Similitud ↑ | Distancia ↓ | Artistas distintos ↑ | Exposición alta ponderada (%) ↓ | Puestos bajos ↑ |
|---|---|---:|---:|---:|---:|---:|
| Original | A | 0.310430 | 0.258522 | 41 | 61.00 | 14 |
| Original | B | 0.325951 | 0.081267 | 46 | 43.12 | 19 |
| Original | C | 0.339983 | 0.200349 | 45 | 26.21 | 24 |
| Original | D | 0.335616 | 0.170251 | 45 | 26.04 | 22 |
| Solo artista | A | 0.320928 | 0.224686 | 42 | 60.24 | 15 |
| Solo artista | B | 0.331502 | 0.091215 | 46 | 45.44 | 19 |
| Solo artista | C | 0.343217 | 0.197461 | 43 | 26.00 | 22 |
| Solo artista | D | 0.340411 | 0.177948 | 43 | 26.95 | 21 |

B es la más próxima a la referencia elegible y la que alcanza más artistas distintos en ambos modos; C tiene mayor similitud y más puestos de popularidad baja. El mínimo de exposición ponderada alta corresponde a D en el modo original y a C en el alternativo. La diferencia entre C y D en el original es pequeña (aproximadamente 0,16 puntos porcentuales); no prueba significación ni preferencia humana.

## Compromisos entre criterios

Se usa dominancia de Pareto exclusivamente sobre estos cinco objetivos, sin pesos éticos ni suma de métricas inconmensurables. Una política domina a otra si no es peor en ninguno de los objetivos y es estrictamente mejor en al menos uno (tolerancia numérica 10^-12). En ambas representaciones A es dominada por B, C y D; B, C y D son no dominadas. Esto no excluye que A pueda tener valor bajo objetivos no evaluados, como una preferencia explícita por artistas conocidos. Tampoco convierte la frontera en una autorización de despliegue. En B se intercambia similitud textual y exposición alta por proporcionalidad y variedad; C favorece similitud y puestos bajos, mientras D presenta menor distancia que C en ambos modos.

## Justificación ética y revisión

| Criterio | Interés que representa | Limitación | Evidencia para reconsiderar |
|---|---|---|---|
| Similitud textual | Oyentes: pertinencia de etiquetas | No mide satisfacción; cobertura desigual | Evaluación consentida por perfil y errores de género |
| Proporcionalidad | Artistas de los tres terciles | La elegibilidad puede heredar sesgos | Auditoría de cobertura, distribución por perfil y acuerdo sobre referencia |
| Artistas distintos | Oyentes y artistas: variedad | No mide diversidad cultural | Cobertura cultural, repetición individual y descubrimiento |
| Reducir exposición alta | Artistas de terciles bajo y medio | Puede perjudicar artistas populares; atención hipotética | Exposición individual, pertinencia y atención autorizada |
| Puestos bajos | Artistas de baja popularidad de la muestra | No implica emergencia ni beneficio real | Posición, cobertura y relevancia consentida |

### Legitimidad

Para la defensa académica el autor justifica una elección condicionada y el docente evalúa la evidencia. No se afirma que los afectados hayan participado o aprobado. Para uso real, el responsable del sistema asumiría la decisión y su rendición de cuentas, con participación de oyentes y artistas de los tres terciles, y revisión independiente del auditor ético. Debe haber posibilidad de reclamación y revisión periódica.

### Registro propuesto de decisión (no aprobado ni ejecutado)

Registrar finalidad y alcance, representación, métrica y referencia, evidencia versionada, afectados consultados, alternativas y compromisos, responsable, revisión independiente y condiciones de reevaluación. Si se modifica el catálogo, se detecta deterioro de pertinencia, aparecen reclamaciones, cambian los objetivos o se dispone de evidencia humana consentida, repetir la auditoría y reconsiderar la elección. No se fijan umbrales normativos sin acuerdo. Mantener el prototipo local; ninguna selección autoriza despliegue público ni modifica el ranking histórico.

## Reproducción

```bash
python side_b_policy_comparison.py --check
python -m unittest discover -s tests -v
```

`--write` regenera únicamente `data/comparacion_etica_v015/policy_comparison.csv` (8 filas). CI contrasta los CSV de las tareas anteriores y el archivo nuevo. Gradio permite cambiar representación y criterio; identifica la política destacada, los compromisos y la legitimidad requerida. La selección es analítica, no un cambio de configuración del recomendador. La integración del manuscrito queda para las tareas de actualización del paper.
