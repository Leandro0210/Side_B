# SIDE B — Explicabilidad individual del efecto de los cupos (v0.16)

## Método

A/B comparte peso de popularidad 0,25; C/D comparte 0,05. Mantener perfil, representación, elegibilidad (similitud textual positiva), puntuación, desempate (puntuación descendente, similitud descendente, MBID ascendente) y K. La única diferencia es la restricción por tercil. No se aplican bloqueos de supervisión; no se modifican los rankings ni el motor.

Primera pasada: recorrer los candidatos ordenados y aceptar hasta K respetando ceil(K/3) por tercil. Si el tercil está lleno, omitir. Si ya se llegó a K, los candidatos restantes no fueron evaluados: no atribuir su exclusión automáticamente al cupo. Segunda pasada: si la primera seleccionó menos de min(K, elegibles), recorrer de nuevo la lista ordenada y añadir candidatos no seleccionados hasta completar los puestos posibles. No volver a ordenar la lista final. El límite inicial no es una cuota mínima garantizada. La relajación global no implica que cada artista haya sido recuperado; se registra la decisión individual.

El módulo reconstruye las dos pasadas en una función de solo lectura y contrasta el orden y la relajación con el motor original. Para cada artista del catálogo se registra elegibilidad, puntuación compartida cuando corresponde, posición base, posiciones sin/con cupo, ocupación previa de su tercil y estados de primera y segunda pasada. Artistas sin similitud positiva no participan en la selección. La comparación es un contrafactual algorítmico, no una estimación causal social.

## Resultados históricos

Dos representaciones, seis perfiles, dos parejas: 24 comparaciones, 476 puestos. Al cotejar los rankings guardados se observan 36 inclusiones, 36 exclusiones y 42 cambios de puesto de artistas que permanecen en ambos rankings. Son eventos artista-consulta-pareja, no artistas únicos. El CLI contrasta las 476 posiciones, identificadores, terciles y puntuaciones redondeadas con el histórico y comprueba estos totales. También informa relajaciones y recuperaciones.

Ejemplo: representación original, perfil electronic, Top-10, A/B. Billy Idol (#7), Primal Scream (#8) y DJ Shadow (#10) salen del ranking; De/Vision (#8), ZUNTATA (#9) y Bob Sinclar (#10) entran. Sus puntuaciones individuales no cambian al activar el cupo.

## Reproducción y alcance

```bash
python side_b_cap_explanation.py --check
python -m unittest discover -s tests -v
```

Para generar `cap_trace.csv` (una fila por artista y comparación) y `cap_summary.csv` (una por comparación), ejecutar `python side_b_cap_explanation.py --check --out ../side_b_cap_trace`. El directorio de salida debe estar fuera del repositorio; no se escriben ni sustituyen las evidencias originales. Gradio incluye selección de K entre 3 y 15; el auditor histórico usa K=10. No se publican acciones humanas ni se muestran secretos. El objetivo de proporcionalidad sigue siendo discutible y no garantiza equidad individual.
