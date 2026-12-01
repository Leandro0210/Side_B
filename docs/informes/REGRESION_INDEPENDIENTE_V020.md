# SIDE B — Regresión matemática independiente (v0.20)

## Alcance

Verificación computacional del catálogo histórico (576 grabaciones, 72 artistas), seis perfiles, cuatro políticas, dos representaciones, Top-10. La referencia queda congelada en los blobs del commit afa15fa397573f76033307afc35cba31b2656031: dataset, recomendaciones por posición y métricas por perfil. Se comprueban los identificadores Git blob de los tres archivos con sus bytes originales (incluye BOM y finales de línea), sin alterar el manifiesto SHA-256 histórico. El hash Git se utiliza como identidad de versión, no como firma de autenticidad. No consultar Internet ni reescribir los resultados.

## Método independiente

1. Leer CSV con biblioteca estándar, verificar identificadores y escoger una fila histórica por artista: etiquetas de grabación disponibles primero, duración disponible después, MBID de grabación ascendente como desempate. Excluir popularidad no comparable; nunca imputar ausencia a cero.
2. Calcular percentil como rango promedio de empates dividido por N. Normalizar etiquetas con casefold, sustituir secuencias no alfanuméricas (salvo subrayado) por subrayado y prefijar g_. Deduplicar etiquetas. Incorporar sampling_genre solo en la representación original.
3. Construir TF-IDF con IDF suavizado ln((1+N)/(1+DF))+1 y normalización L2. La consulta de una sola etiqueta es un vector unitario, por lo que el coseno es su coordenada en el vector del artista. Redondear similitud a 12 decimales, exigir similitud positiva.
4. Calcular score=(1-w)*similitud+w*percentil; ordenar por score descendente, similitud descendente y MBID ascendente. El histórico de robustez no redondea el score antes de ordenar; el motor del panel lo redondea a 12 decimales. Cotejar ambos, no ocultar posibles cambios de desempate. Para B/D seleccionar hasta ceil(K/3) por tercil en primera pasada; cuando falten puestos posibles recuperar artistas restantes en orden base, sin reordenar la salida.
5. Contrastar cada posición por clave representación/perfil/política/puesto y campos de identidad, tercil, grabación histórica, similitud y score. Contrastar elegibilidad y puestos por tercil, relajación, medias y exposición ponderada por perfil. Tolerancia absoluta histórica: 0,5×10^-6 + 10^-11 por redondeo a seis decimales y margen de aritmética flotante. Sin tolerancia de identidad, orden o recuentos.
6. Solo después importar el motor del panel, con bloqueos desactivados, y contrastar orden, elegibilidad, tercil, grabación, similitud, percentil y score de todos los candidatos elegibles. Tolerancia absoluta 2×10^-12 por el redondeo del motor. No usar el motor en la reconstrucción independiente. La grabación histórica no equivale a la grabación corregida de presentación.

## Cotejo preliminar independiente

Una reconstrucción adicional en JavaScript sobre los archivos exactos del commit de referencia reprodujo 476/476 posiciones (240 original y 236 solo artista), 48/48 escenarios, 8 relajaciones y 992 eventos de elegibilidad acumulados por representación, perfil y política. No hubo discrepancias de identidad, posición, tercil, nombre ni grabación histórica. Error máximo de similitud 4,983010000181309×10^-7; score 4,99934361075649×10^-7. Son diferencias frente a los CSV redondeados, no estimaciones de error predictivo. La nueva implementación Python tiene comprobaciones separadas; su resultado se obtiene al ejecutar el CLI y CI, no se presupone a partir de este cotejo preliminar.

## Reproducción

```bash
python side_b_independent_regression.py --check
python side_b_independent_regression.py --check --out ../side_b_regresion
python -m unittest discover -s tests -v
```

El CLI sale con código no cero ante discrepancias o referencias inválidas. La salida opcional externa contiene JSON de diagnóstico y CSV por posición y escenario; no se modifica el repositorio. En Gradio se ejecuta bajo demanda y presenta escenarios y discrepancias. Las pruebas alteran copias en memoria, no las referencias originales. La regresión comprueba reproducibilidad del cálculo en esta muestra y estas reglas; no demuestra pertinencia, justicia, independencia institucional ni validez causal social. La congelación de dependencias se aborda por separado.
