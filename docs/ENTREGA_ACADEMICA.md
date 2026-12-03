# SIDE B — Cierre de entrega académica

**Decisión de alcance:** concluir el desarrollo del prototipo local con las mejoras 1–12 verificadas. No iniciar nuevas funcionalidades, nuevas recolecciones, estudios con participantes, publicación editorial ni despliegue público. El cierre documental organiza los resultados existentes; no sustituye una evaluación externa.

## Estado del proyecto

- Base técnica validada: `0044dbd2ac6087c1da99aaabd15819cefca07fda`, [CI exitoso Windows y Ubuntu](https://github.com/Leandro0210/Side_B/actions/runs/46745637759).
- Validación local de esa base: 175 pruebas ejecutadas, 174 aprobadas, 1 omitida (archivo local opcional); 476/476 posiciones, 48/48 escenarios, 992 cotejos de candidatos elegibles, 8 escenarios con relajación, 0 discrepancias. Arranque Gradio en localhost comprobado. Advertencias no bloqueantes de asyncio; inspección visual integral no acreditada.
- Entorno exacto de paquetes: 67 en Linux y 68 en Windows; Python 3.12.16/3.12.10 respectivamente. Verificar CI de la versión de cierre para confirmar los cambios documentales.
- No se cambian resultados históricos, motor de recomendación, manuscrito PDF, archivos de figuras ni dependencias. El manifiesto de integridad permanece vigente.

## Mapa de evidencias de los siete criterios

| Criterio (peso de rúbrica) | Evidencia disponible | Límite explícito |
|---|---|---|
| Descripción y objetivo (10) | [README](../README.md), [modelo](guias/MODELO.md), app Gradio | Ranking experimental de artistas, no reproducción de audio |
| Stakeholders y datos (10) | [Diccionario](DICCIONARIO_DATOS.md), [gobernanza](gobernanza/GOBERNANZA_V017.md), [aviso](gobernanza/AVISO_REUTILIZACION.md) | Muestreo no representativo, RACI propuesto; participación no verificada |
| Sesgo y equidad (15) | [Robustez](informes/ROBUSTEZ.md), [exposición](informes/EXPOSICION_PONDERADA_V013.md), [distancia](informes/DISTANCIA_DISTRIBUTIVA_V014.md), [comparación](informes/COMPARACION_ETICA_V015.md) | C maximiza similitud proxy; B minimiza distancia distributiva; no hay criterio normativo universal |
| Privacidad y explicabilidad (15) | [Privacidad](PRIVACIDAD_EXPLICABILIDAD.md), [trazas de cupos](informes/EXPLICABILIDAD_CUPOS_V016.md), [protocolo futuro](informes/PROTOCOLO_EVALUACION_V022.md) | No publicar datos humanos; autorización y retención pendientes |
| Supervisión, seguridad y responsabilidad (20) | [Controles](informes/CONTROLES_ETICOS_SEGURIDAD.md), [reclamaciones](gobernanza/RECLAMACIONES_V018.md), [regresión](informes/REGRESION_INDEPENDIENTE_V020.md) | Token/HMAC locales, no autenticación multiusuario ni recuperación externa validada |
| Impacto social y riesgos (15) | [Matriz](matriz_riesgos.csv), [riesgos residuales](informes/RIESGOS_RESIDUALES_V019.md) | 11 riesgos abiertos, 5 altos, 22 criterios pendientes; impactos sociales no medidos |
| Mitigación y conclusión (15) | [Dictamen](informes/DICTAMEN_ETICO_V011.md), [comparación de políticas](informes/COMPARACION_ETICA_V015.md), [regresión](informes/REGRESION_INDEPENDIENTE_V020.md) | Evidencia computacional reproducible, no satisfacción ni equidad probadas |

Los siete criterios cuentan con evidencia identificable. Los pesos son los de la rúbrica, no calificaciones asignadas. No se estima una nota final.

## Estado de las mejoras

Las tareas 1–12 (retirada de evidencia del árbol vigente, coherencia de representaciones, exposición ponderada, distancia distributiva, comparación ética, trazas de cupos, gobernanza, reclamaciones, riesgos residuales, regresión independiente, dependencias y protocolo de NE) están implementadas y verificadas en la base indicada. La retirada histórica no está cerrada.

La revisión bibliográfica, ampliación editorial de método y resultados y sincronización Word/PDF (tareas 13–16) se posponen por decisión del autor. El PDF vigente se conserva como manuscrito académico previo, acompañado de los informes actuales; no se presenta como versión editorial actualizada a v0.22. El cierre de repositorio abarca documentación y comprobaciones existentes (parte de las tareas 17–18), no una nueva publicación. La defensa y diapositivas (tarea 19) quedan pendientes de instrucciones del autor.

## Entrega y privacidad

Usar exclusivamente el árbol vigente revisado, no versiones históricas ni clones completos como paquete de entrega. El repositorio contiene un historial previo a la retirada de evidencia humana; se detectaron ramas antiguas que aún conservan archivos retirados. El cambio de visibilidad, gestión de acceso, retirada de ramas e historial, y revisión de copias externas requieren autorización y un procedimiento separado con el responsable académico. No se declara que la retirada histórica esté resuelta. No publicar un release ni distribuir el enlace a un historial que conserve evidencia retirada sin resolver ese control.

Una vez autorizada la distribución de la edición vigente y revisadas las condiciones de terceros, puede prepararse un ZIP solo de los archivos versionados del commit actual con `git archive`, sin carpeta .git, entornos virtuales ni datos locales. Verificar el contenido y usar un canal de entrega restringido al docente. En una copia sin Git, la comprobación de rutas versionadas se informa como pendiente, no aprobada automáticamente. La demostración usa únicamente localhost. No crear reclamaciones o expedientes reales para defender el proyecto.
