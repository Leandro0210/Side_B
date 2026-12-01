# SIDE B — Exposición ponderada por posición (v0.13)

## Alcance y fuente

Corrección de la observación docente sobre exposición dependiente de la posición. Se utilizan exclusivamente los rankings históricos de `data/robustez_v0_2/robustness_recommendations.csv`: 476 puestos, 48 escenarios (dos representaciones, seis perfiles, cuatro políticas), Top-10 salvo nueve candidatos en el perfil latino sin etiqueta de muestreo. No se modifica el motor, catálogo, ranking, manifestos ni se aplican bloqueos de supervisión.

## Método

Para una posición r comenzando en 1, w(r) = 1/log₂(r+1). Para cada tercil g, se calcula la suma de los pesos de sus puestos y se divide por la suma de todos los pesos del escenario. La frecuencia sin ponderar divide el conteo por el número de puestos. El peso se reinicia por perfil, no se numera una lista concatenada. El agregado de seis perfiles divide la suma de pesos del tercil de todas las consultas por la suma de pesos de todos los puestos (no la media simple de porcentajes por perfil). En el modo alternativo, el perfil con nueve puestos aporta ligeramente menos peso total. Los tres terciles suman 1 antes de redondear.

## Resultados del tercil alto

| Representación | Política | Puestos | Frecuencia (%) | Exposición ponderada (%) |
|---|---|---:|---:|---:|
| Original | A | 36/60 | 60,00 | 61,00 |
| Original | B | 21/60 | 35,00 | 43,12 |
| Original | C | 18/60 | 30,00 | 26,21 |
| Original | D | 18/60 | 30,00 | 26,04 |
| Solo artista | A | 34/59 | 57,63 | 60,24 |
| Solo artista | B | 22/59 | 37,29 | 45,44 |
| Solo artista | C | 18/59 | 30,51 | 26,00 |
| Solo artista | D | 19/59 | 32,20 | 26,95 |

Los cuatro valores ponderados originales coinciden al redondear a dos decimales con los del informe SIRA (27/11/2026, sección 3). También se contrasta la exposición por perfil con el CSV de robustez existente, con tolerancia absoluta de 10^-6 por su redondeo.

## Interpretación y límites

Los pesos representan un modelo hipotético de atención, no impresiones, clics, escuchas ni ingresos observados. La menor cuota del tercil alto no constituye por sí sola un criterio de equidad. La representación alternativa cambia la elegibilidad. La elección normativa y la distancia distributiva frente a los elegibles se tratarán por separado.

## Reproducción

```bash
python side_b_weighted_exposure.py --check
python -m unittest discover -s tests -v
```

`--write` regenera únicamente los CSV derivados en `data/exposicion_ponderada_v013/`. `--check` comprueba las cifras sin escribir. Los dos archivos contienen 144 filas por perfil y 24 agregadas (una por tercil), con conteos, denominadores, proporciones y sumas de pesos. Las proporciones se guardan de 0 a 1; Gradio las muestra como porcentajes. CI ejecuta la comprobación y las pruebas unitarias.
