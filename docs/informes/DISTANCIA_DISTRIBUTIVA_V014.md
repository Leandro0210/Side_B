# SIDE B — Distancia distributiva respecto a los elegibles (v0.14)

## Alcance

Se reproduce el análisis adicional del informe SIRA, sección 4 (27/11/2026). Se mantienen los rankings históricos y las dos representaciones, seis perfiles, cuatro políticas, 48 escenarios y 476 puestos. La exposición se recalcula con el módulo de la tarea 3. Los conteos elegibles se obtienen de `data/robustez_v0_2/robustness_by_profile.csv`; una prueba los contrasta con el conjunto elegible del motor original. Las cuatro políticas comparten el conjunto elegible en cada perfil y representación. No se aplican bloqueos.

## Método

Para cada perfil y política, P_g = candidatos elegibles del tercil g / total de elegibles; E_g = suma de pesos del tercil g / suma de pesos de la lista, con w(r)=1/log₂(r+1). Se calcula D = 0,5 × Σ_g |E_g − P_g|. Ambos vectores son distribuciones normalizadas; un grupo sin elegibles recibe P_g=0, no se divide por ese grupo. D está entre 0 y 1. El agregado es la media aritmética de las seis distancias por política y representación, con peso idéntico por consulta, incluso cuando la lista latina alternativa solo tiene nueve puestos. No equivale a calcular la distancia entre las distribuciones promedio.

## Resultados

| Política | Original, media D | Solo artista, media D |
|---|---:|---:|
| A | 0.258522 | 0.224686 |
| B | 0.081267 | 0.091215 |
| C | 0.200349 | 0.197461 |
| D | 0.170251 | 0.177948 |

Los resultados originales redondeados a tres decimales (0,259; 0,081; 0,200; 0,170) coinciden con el informe docente. B tiene la menor distancia media en ambos modos. Esto es un resultado descriptivo de proporcionalidad, no una afirmación de equidad universal ni una prueba de preferencias humanas.

## Interpretación

La referencia elegible puede heredar sesgos de muestreo, disponibilidad y etiquetas. Cambiar la representación también modifica la elegibilidad. La distancia pondera diferencias entre terciles, no garantiza igualdad de artistas individuales. La atención por posición es hipotética. Elegir la proporcionalidad como objetivo normativo, sus tolerancias y legitimidad requiere una decisión explícita con los afectados; se aborda en una tarea posterior.

## Reproducción

```bash
python side_b_distributive_distance.py --check
python -m unittest discover -s tests -v
```

`--write` genera únicamente `data/distancia_distributiva_v014/distance_by_profile.csv` (48 filas) y `distance_overall.csv` (8 filas). Las proporciones y distancias se almacenan de 0 a 1. Las proporciones agregadas se muestran como medias de perfiles, mientras D se calcula antes de promediar. CI verifica las salidas sin escribir. Gradio permite seleccionar representación y perfil, comparar distancias y visualizar la composición elegible frente a la exposición ponderada.
