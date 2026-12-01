# SIDE B — Protocolo futuro de evaluación humana v0.22

## Alcance y autorización

Propuesta para un estudio NUEVO, aún no autorizado ni realizado. No recuperar, importar ni reconstruir los relatos retirados. Las pruebas son sintéticas y no constituyen resultados humanos. No iniciar recolección sin consentimiento/autorización verificables, aprobación del responsable académico, finalidad, derecho de retirada, custodia, retención y revisión de difusión. El consentimiento no se infiere de un archivo o una ejecución exitosa. No pedir identidad real ni datos de contacto dentro del formulario; los seudónimos no garantizan anonimato. No introducir datos personales en notes. Los archivos de asignación, clave, formularios y análisis se mantienen fuera del repositorio, con acceso restringido. No publicar resultados individuales ni agregados de celdas pequeñas sin revisión de divulgación.

## Diseño prospectivo y congelación

Evaluar únicamente A/C en representación solo_etiquetas_artista, históricamente definida en el evaluador previo; no mezclar con la representación original del artículo. La unidad es artista, con un ejemplo ilustrativo histórico. Antes de un estudio real se debe verificar por escucha la aptitud de los ejemplos y decidir una clave/protocolo nuevo si hay correcciones: no afirmar que la grabación histórica es adecuada. Usar los mismos candidatos presentados para ambas políticas: unión de artistas por perfil, un juicio por candidato compartido. Ocultar política, posición, tercil y score. El evaluador aleatoriza de forma determinista el orden por seudónimo/perfil; no garantiza cegamiento respecto a popularidad conocida. Acordar previamente escala, instrucciones, criterios de selección y exclusión, perfiles asignados y análisis. La familiaridad sí/no puede recogerse como dato auxiliar opcional; no se usa para imputar relevancia.

La preparación registra el seudónimo (P seguido de 2–8 dígitos) y perfiles en private/assignments_v022.json, antes de entregar la hoja. El registro incluye SHA-256 de la clave canónica y representación. La clave de evaluación fija artistas y posiciones A/C; no sustituir durante el estudio. La huella detecta cambios de clave respecto al registro, no prueba autenticidad ni evita modificar ambos archivos. Conservar asignaciones de hojas nunca recibidas; no inferir denominadores de archivos entregados. No se admite sobreescritura de asignaciones/hojas; correcciones, retirada de consentimiento y cambios de diseño deben manejarse por procedimiento privado acordado y auditado, no modificando silenciosamente el estudio. Congelar el conjunto de asignaciones antes de comenzar análisis; el programa no impide nuevas asignaciones posteriores, por lo que el responsable debe conservar una versión final fechada. No migrar lotes anteriores sin revisión metodológica y autorización.

## Estados de respuesta

| Estado | Interpretación | Cuenta en media |
|---|---|---|
| valid | Entero 1–5: relevancia muy baja a muy alta | Sí |
| ne | NE explícito: no evaluado (no conoce/no puede evaluar según instrucciones) | No |
| blank | Fila recibida, casilla vacía | No |
| missing_row | Candidato asignado sin fila (incluye hoja o perfil no recibido) | No |
| Inválido | Otro valor, duplicado, candidato o perfil no asignado | No: rechazar lote y revisar |

Distinguir NE de falta de familiaridad: se puede valorar una obra no conocida si se ha evaluado de acuerdo con las instrucciones. No convertir NE, blanco o fila ausente a 0, 1 ni media. No inferir puntuaciones a partir de texto. Valores no válidos detienen el análisis antes de escribir resultados nuevos; no considerar salidas antiguas válidas ante un error.

## Denominadores y comparación

Para cada persona-perfil asignada, E es número de artistas distintos en la unión A/C; V es número de valoraciones válidas. E = V + NE + blanco + filas ausentes. Cobertura V/E, cada tasa de ausencia sobre E; informar numerador y denominador. Para A y C registrar por separado E, V y estados: un artista compartido cuenta una vez en la unión, y una vez en cada política. Las medias parciales de política son solo diagnóstico de cobertura de la hoja, no comparación de políticas ni sustituto de la media pareada. Si no hay valoraciones válidas, la media queda ausente, no cero.

Análisis principal completo por unión: una persona-perfil es incluida si V=E. Calcular media A y media C sobre sus listas efectivas (no asumir diez posiciones; el perfil latino histórico tiene nueve por política). Diferencia D_i=media C_i−media A_i. Agregar dentro de cada perfil con peso igual por persona-perfil completa; calcular sobre valores no redondeados, redondear solo al exportar. No combinar perfiles ni afirmar independencia entre perfiles de una misma persona. Informar personas-perfil asignadas, hojas recibidas (incluye hojas sin filas para ese perfil), completas, excluidas, cobertura pareada y estados por política y unión. Si no hay pares completos, n=0 y medias ausentes. Una hoja recibida no implica evaluación completa. No elegir casos según el signo de la diferencia. No considerar que excluir incompletos elimina sesgo: posible ausencia no aleatoria y selección de evaluadores completos; describir pérdida y comparar patrones de ausencia antes de interpretar. No inferir equivalencia, significación, satisfacción global o causalidad con estas métricas; cualquier prueba inferencial futura requiere diseño, tamaño muestral y análisis acordados.

## Archivos privados y reproducción

`analysis/coverage_by_participant_profile.csv`: cada persona-perfil asignada, estados separados, cobertura, medias válidas parciales A/C, motivo de exclusión y recepción de hoja. `analysis/per_participant_profile.csv`: únicamente pares completos. `analysis/summary_by_profile.csv`: todos los perfiles asignados, incluso sin pares, recuentos y proporciones y medias de pares completos. Valores ausentes se exportan en blanco. Las tasas son fracciones 0–1; las puntuaciones 1–5 y diferencias −4 a +4. No registrar relatos ni datos de identidad en salidas de análisis. No cargar estos archivos en Gradio ni GitHub.

Comprobación sin participantes ni archivos reales:

```bash
python validacion_humana_side_b.py check
```

Solo si se obtiene autorización para un estudio nuevo, preparar cada seudónimo en un directorio privado nuevo (ejemplo de sintaxis, no iniciar ahora):

```bash
python validacion_humana_side_b.py prepare --rankings data/robustez_v0_2/robustness_recommendations.csv --dataset data/dataset_v1/side_b_dataset.csv --out ../side_b_estudio_privado_v022 --participant P01 --profiles pop rock
python validacion_humana_side_b.py analyze --out ../side_b_estudio_privado_v022
```

La salida requiere una ruta explícita fuera del repositorio; el evaluador no lee por defecto el directorio legado v0.3. Los archivos reales no se usan en CI, Gradio sigue mostrando solo la nota de retirada y protocolo. No se cambian rankings históricos, dataset ni métricas computacionales.
