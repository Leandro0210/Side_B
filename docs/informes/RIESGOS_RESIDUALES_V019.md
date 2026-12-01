# SIDE B — Evaluación residual y criterios verificables de cierre (v0.19)

## Método y decisión

Revisión del 01/12/2026. La matriz inicial de 11 riesgos conserva los identificadores, P, I, prioridad, responsables y referencias de diagnóstico originales. Se actualizan mitigaciones y pendientes y se añade el [registro residual](../gobernanza/riesgos_residuales_v019.json). P e I iniciales son juicios cualitativos (1–5); prioridad=P×I; alta 15–25, media 8–14, baja 1–7.

**No se ha medido la reducción residual real.** Se mantienen provisionalmente P e I iniciales como referencia conservadora de planificación mientras falta evidencia suficiente para reestimarlas. No son cotas estadísticas ni probabilidades observadas. No inferir que los controles sean ineficaces ni reducir puntuaciones por pruebas verdes. Resultado provisional: 11 abiertos, 5 altos, 6 medios, 0 cerrados. Cada riesgo tiene dos criterios externos verificables (22 en total), todos pendientes de revisión humana.

| ID | Inicial | Residual provisional | Riesgo que permanece |
|---|---:|---:|---|
| R01 | 16/25 | 16/25 | La exposición ponderada y los compromisos A/B/C/D están cuantificados, pero no hay criterio normativo acordado ni evidencia de beneficio real. |
| R02 | 15/25 | 15/25 | 499/576 grabaciones sin género, 311/576 sin oyentes y 78/576 sin duración: los respaldos no resuelven los faltantes. |
| R03 | 8/25 | 8/25 | Se corrigieron ejemplos mediante metadatos; queda un artista sin ejemplo y no existe comprobación por escucha. |
| R04 | 12/25 | 12/25 | La clave compartida y HMAC funcionan localmente, pero no acreditan identidades, separación de funciones ni independencia. |
| R05 | 12/25 | 12/25 | El árbol vigente excluye evidencia humana, pero no se acredita autorización, retención ni revisión de copias anteriores. |
| R06 | 16/25 | 16/25 | Se retiraron los relatos de la edición vigente, pero no se ha acreditado permiso de difusión ni control de copias históricas. |
| R07 | 12/25 | 12/25 | 47/72 artistas corresponden a US o GB y no hay artistas con país BO en la muestra; no hay marco poblacional validado. |
| R08 | 15/25 | 15/25 | La app está limitada a localhost; no se acredita autenticación de producción, seguridad externa ni permiso completo de reutilización. |
| R09 | 12/25 | 12/25 | Las cadenas HMAC detectan cambios internos, no garantizan detectar borrado total o truncamiento final ni recuperación de la clave. |
| R10 | 12/25 | 12/25 | El idioma no está modelado y no se han medido preferencias idiomáticas; no se conoce reducción de este riesgo. |
| R11 | 16/25 | 16/25 | Métricas reproducibles y explicaciones no equivalen a satisfacción, beneficio económico ni efecto causal; falta validación humana. |

## Evidencias y criterios

### R01 — Concentración de exposición en artistas de popularidad alta

**Control:** Comparación multicriterio, exposición ponderada, distancia y traza de cupos en ambas representaciones.

**Responsable operativo:** Equipo de modelos. Aprobación: responsable del sistema; revisión: auditor independiente (roles propuestos, no nombramientos acreditados).

| Criterio | Evidencia exigida | Estado |
|---|---|---|
| R01-C01: Acordar criterio, población, umbral y responsable antes de evaluar; registrar objeciones de oyentes y artistas. | Acta de consulta y aprobación independiente, criterio y umbral versionados. | Pendiente |
| R01-C02: Contrastar pertinencia por perfil y exposición por tercil con evaluación humana autorizada; verificar el umbral acordado en ambos modos. | Protocolo, denominadores, métricas por perfil y dictamen firmado. | Pendiente |

Evidencia disponible: `docs/informes/COMPARACION_ETICA_V015.md`; `docs/informes/EXPLICABILIDAD_CUPOS_V016.md`.

### R02 — Metadatos incompletos de género, duración o popularidad

**Control:** Inventario de variables, procedencia, reporte de calidad y avisos de ausencia.

**Responsable operativo:** Responsable de datos. Aprobación: responsable del sistema; revisión: auditor independiente (roles propuestos, no nombramientos acreditados).

| Criterio | Evidencia exigida | Estado |
|---|---|---|
| R02-C01: Auditar faltantes por género y subgrupo con denominadores y fuente; contrastar errores en una muestra definida antes de revisar. | Informe de cobertura y muestra de contraste documentada. | Pendiente |
| R02-C02: Acordar límites de faltantes y errores según finalidad; verificar que se cumplen o restringir explícitamente el alcance. | Criterios aprobados y reporte de aceptación independiente. | Pendiente |

Evidencia disponible: `docs/DICCIONARIO_DATOS.md`; `data/dataset_v1/quality_report.json`; `docs/gobernanza/AVISO_REUTILIZACION.md`.

### R03 — Mostrar fragmentos no musicales como canciones

**Control:** Control de grabaciones ilustrativas y posibilidad de reclamación.

**Responsable operativo:** Responsable de catálogo. Aprobación: responsable del sistema; revisión: auditor independiente (roles propuestos, no nombramientos acreditados).

| Criterio | Evidencia exigida | Estado |
|---|---|---|
| R03-C01: Revisar por escucha todos los ejemplos visibles (o retirar los no verificables); registrar resultado por artista. | Lista de revisión musical con denominador y fuente autorizada. | Pendiente |
| R03-C02: Resolver el ejemplo faltante o mantenerlo explícitamente sin canción; comprobar cero ejemplos conocidos no aptos visibles. | Informe editorial, segunda revisión y prueba de visualización. | Pendiente |

Evidencia disponible: `docs/informes/CALIDAD_CATALOGO_V09.md`; `docs/gobernanza/RECLAMACIONES_V018.md`.

### R04 — Manipulación o uso no autorizado de la supervisión

**Control:** Supervisión, expedientes firmados, validación de permisos y RACI propuesto.

**Responsable operativo:** Responsable de seguridad. Aprobación: responsable del sistema; revisión: auditor independiente (roles propuestos, no nombramientos acreditados).

| Criterio | Evidencia exigida | Estado |
|---|---|---|
| R04-C01: Asignar responsables y permisos individuales; probar separación de funciones, revocación y rechazo de accesos indebidos. | Matriz de permisos aplicada y pruebas de acceso revisadas. | Pendiente |
| R04-C02: Auditar el flujo de decisiones y escalamiento con revisión independiente; documentar conflictos de interés. | Acta de revisión y acciones correctivas verificadas. | Pendiente |

Evidencia disponible: `docs/informes/CONTROLES_ETICOS_SEGURIDAD.md`; `docs/gobernanza/RECLAMACIONES_V018.md`.

### R05 — Publicación involuntaria de valoraciones individuales

**Control:** Retirada, rutas privadas ignoradas, minimización y registro local protegido.

**Responsable operativo:** Responsable de datos. Aprobación: responsable del sistema; revisión: auditor independiente (roles propuestos, no nombramientos acreditados).

| Criterio | Evidencia exigida | Estado |
|---|---|---|
| R05-C01: Inventariar y revisar las copias, historial y permisos de acceso; resolver difusión no autorizada sin afirmar borrado no comprobado. | Acta privada de revisión y registro de acciones sobre copias y accesos. | Pendiente |
| R05-C02: Acordar finalidad, autorizaciones y retención antes de reutilizar información humana; verificar cero archivos privados en la versión a distribuir. | Registro privado de permisos y revisión de publicación versionada. | Pendiente |

Evidencia disponible: `docs/PRIVACIDAD_EXPLICABILIDAD.md`; `docs/informes/ESTUDIO_EXPLORATORIO_V08.md`.

### R06 — Difundir evidencia humana sin autorización verificable o confundirla con calificaciones completas

**Control:** Retirada y separación estricta de evidencia computacional y humana.

**Responsable operativo:** Auditor ético. Aprobación: responsable del sistema; revisión: auditor independiente (roles propuestos, no nombramientos acreditados).

| Criterio | Evidencia exigida | Estado |
|---|---|---|
| R06-C01: Verificar en privado autorizaciones aplicables y revisar copias históricas; conservar retirada si no existe autorización suficiente. | Registro privado de autorización o decisión de no reutilización y tratamiento de copias. | Pendiente |
| R06-C02: Si se propone una nueva evaluación A/C, usar respuestas originales por candidato con consentimiento y denominadores; nunca reconstruir notas desde relatos. | Protocolo aprobado, datos autorizados y auditoría de procedencia; si no se realiza, no afirmar preferencias humanas. | Pendiente |

Evidencia disponible: `docs/informes/ESTUDIO_EXPLORATORIO_V08.md`; `docs/PRIVACIDAD_EXPLICABILIDAD.md`.

### R07 — Muestreo geográfico y musical no representativo

**Control:** Descripción de muestreo, procedencia y límites de generalización.

**Responsable operativo:** Responsable de datos. Aprobación: responsable del sistema; revisión: auditor independiente (roles propuestos, no nombramientos acreditados).

| Criterio | Evidencia exigida | Estado |
|---|---|---|
| R07-C01: Definir población objetivo, marco de muestreo y cobertura regional, cultural e idiomática; medir inclusión por estrato. | Diseño muestral y tabla de cobertura con denominadores. | Pendiente |
| R07-C02: Acordar criterios de representatividad para la finalidad y contrastar con muestra independiente; si no se cumplen, limitar las inferencias. | Comparación externa y revisión documentada del alcance. | Pendiente |

Evidencia disponible: `docs/DICCIONARIO_DATOS.md`; `data/dataset_v1/quality_report.json`.

### R08 — Publicación del prototipo sin controles de producción

**Control:** Restricción local, gobernanza de datos y protocolo de incidentes.

**Responsable operativo:** Responsable de despliegue. Aprobación: responsable del sistema; revisión: auditor independiente (roles propuestos, no nombramientos acreditados).

| Criterio | Evidencia exigida | Estado |
|---|---|---|
| R08-C01: Antes de cualquier despliegue compartido, verificar autenticación individual, TLS, cifrado, límites, pruebas de seguridad y respuesta a incidentes. | Informe de seguridad independiente y ensayo de contención. | Pendiente |
| R08-C02: Resolver licencias y términos pendientes, obtener autorizaciones aplicables, asignar roles y aprobar alcance de operación. | Revisión jurídica o de condiciones documentada y decisión humana explícita; sin ella mantener local. | Pendiente |

Evidencia disponible: `docs/informes/CONTROLES_ETICOS_SEGURIDAD.md`; `docs/gobernanza/AVISO_REUTILIZACION.md`.

### R09 — Pérdida del registro HMAC, clave o trazabilidad

**Control:** Escritura atómica y cadenas separadas de decisiones y reclamaciones.

**Responsable operativo:** Responsable de seguridad. Aprobación: responsable del sistema; revisión: auditor independiente (roles propuestos, no nombramientos acreditados).

| Criterio | Evidencia exigida | Estado |
|---|---|---|
| R09-C01: Definir custodia de clave, respaldo cifrado y anclaje externo de ambos historiales; comprobar detección de pérdida o truncamiento. | Procedimiento y ensayo de pérdida controlada. | Pendiente |
| R09-C02: Restaurar ambos registros en entorno aislado con clave custodiada y cotejar recuentos y firmas con el anclaje independiente. | Acta de restauración exitosa y responsable asignado. | Pendiente |

Evidencia disponible: `docs/informes/CONTROLES_ETICOS_SEGURIDAD.md`; `docs/gobernanza/RECLAMACIONES_V018.md`.

### R10 — Ignorar preferencias idiomáticas al recomendar

**Control:** Limitación explícita y vía propuesta de consulta y reclamación.

**Responsable operativo:** Equipo de modelos. Aprobación: responsable del sistema; revisión: auditor independiente (roles propuestos, no nombramientos acreditados).

| Criterio | Evidencia exigida | Estado |
|---|---|---|
| R10-C01: Definir perfiles voluntarios de idioma, etiquetado contrastado y protocolo consentido; no inferir idioma o identidad de personas. | Protocolo aprobado y revisión de cobertura por idioma. | Pendiente |
| R10-C02: Evaluar pertinencia por perfil idiomático con denominadores y criterios acordados; limitar uso si faltan datos. | Informe de evaluación y decisión de alcance. | Pendiente |

Evidencia disponible: `docs/PRIVACIDAD_EXPLICABILIDAD.md`; `docs/gobernanza/GOBERNANZA_V017.md`.

### R11 — Inferir preferencia humana o impacto causal con métricas proxy

**Control:** Separación de proxies, análisis multicriterio y trazabilidad contrafactual.

**Responsable operativo:** Auditor ético. Aprobación: responsable del sistema; revisión: auditor independiente (roles propuestos, no nombramientos acreditados).

| Criterio | Evidencia exigida | Estado |
|---|---|---|
| R11-C01: Para afirmar preferencia, aplicar protocolo consentido por candidato y reportar incertidumbre y denominadores; evitar conclusiones de equivalencia sin evidencia. | Evaluación humana autorizada, análisis reproducible y revisión independiente. | Pendiente |
| R11-C02: Para afirmar efecto causal social, usar diseño causal adecuado y evidencia de resultados reales; de otro modo mantener afirmaciones descriptivas. | Auditoría de afirmaciones del manuscrito y revisión del diseño antes de ampliar conclusiones. | Pendiente |

Evidencia disponible: `docs/informes/COMPARACION_ETICA_V015.md`; `docs/informes/EXPLICABILIDAD_CUPOS_V016.md`.

## Procedimiento de revisión y aceptación

El responsable registra alcance, versión, evidencia, criterios y umbrales acordados antes de evaluar, afectados consultados, P/I revisados y justificación, fecha, decisión y revisión independiente. Puede mantener abierto, mitigar adicionalmente, restringir alcance o proponer aceptación residual explícita; aceptar no equivale a eliminar riesgo. No se permite aprobar automáticamente ni editar estados desde Gradio. Si falla un control, se detiene la actividad afectada y se investiga; si hay incidente grave, aplicar el protocolo de reclamaciones y escalamiento. Revisar al cambiar datos, política, finalidad, términos de proveedor, aparición de reclamaciones o evidencia nueva; además, proponer revisión antes de cada versión pública de artefactos. No existen umbrales acordados de relevancia o equidad: deben definirse con responsables y afectados antes de comprobarlos. El control de licencias se incluye como condición transversal de salida de R08, sin afirmar que el registro histórico original agote todos los riesgos.

**No autorizado el despliegue público**. El uso académico local solo se mantiene con limitaciones y controles técnicos. No se han obtenido permisos nuevos, evaluaciones humanas ni revisiones independientes.

## Reproducción

```bash
python side_b_residual_risks.py --check
python side_b_residual_risks.py --check --out ../side_b_riesgos
```

El diagnóstico ejecuta controles anteriores y coteja faltantes, comparación multicriterio (incluye exposición y distancia), trazas de cupos, registro de gobernanza y reclamaciones sintéticas en directorio temporal. Una falla no se oculta; un control pendiente no se convierte en OK por ausencia. El diagnóstico no lee expedientes reales ni publica información humana. Gradio muestra el registro y condiciones de cierre, con diagnóstico bajo demanda. Se mantiene el diagnóstico histórico v0.10 por compatibilidad.
