# SIDE B — Gobernanza ética (v0.17)

Registro canónico: [registro_v017.json](registro_v017.json). El alcance es el prototipo académico local. La revisión del 01/12/2026 identifica responsabilidades propuestas y distingue evidencias de participación: no existe constancia de consulta de oyentes, artistas o proveedores ni nombramiento de auditor independiente. La retroalimentación docente no equivale a aprobación de terceros ni permiso legal.

## Actores

| Actor | Interés | Riesgo | Consulta propuesta |
|---|---|---|---|
| Oyentes | Pertinencia, privacidad y elección informada | Recomendaciones irrelevantes, perfilado o exposición de hábitos | Consulta consentida por perfil, explicación y canal de reclamación |
| Artistas del tercil bajo | Oportunidades de visibilidad sin estigmatización | Invisibilidad, etiquetas incorrectas y falsa equivalencia con emergentes | Consulta sobre representación, corrección de metadatos y reclamación |
| Artistas del tercil medio | Visibilidad proporcional y pertinencia | Desplazamiento por cupos y etiquetas incompletas | Consulta sobre objetivos y revisión de exposición por artista |
| Artistas del tercil alto | No sufrir penalizaciones injustificadas | Pérdida de exposición hipotética por cupos | Consulta sobre objetivos, explicación de restricciones y reclamación |
| MusicBrainz / ListenBrainz y comunidades | Atribución, licencias, carga razonable y privacidad | Uso comercial no autorizado, abuso de API, inferencias indebidas | Cumplir condiciones y consultar al proveedor ante dudas; sin afiliación implícita |
| Desarrollador / autor | Reproducibilidad e integridad | Errores, conflicto entre evaluación y desarrollo | Mantener evidencias, documentar cambios y ejecutar pruebas |
| Responsable del sistema (rol propuesto) | Rendición de cuentas y decisión legítima | Autorizar usos sin evidencia o revisión | Aprobar criterios, usos y gestión de riesgos por escrito |
| Auditor ético (rol propuesto) | Revisión independiente y acceso a evidencia | Conflicto de interés o falsa certificación | Revisar riesgos, métricas y reclamaciones; abstenerse ante conflicto |
| Docente / responsable académico | Evaluación del alcance académico | Confundir aprobación académica con autorización legal | Revisar evidencia y orientar investigación futura |

## Matriz RACI propuesta

| Actividad | Desarrollador | Responsable | Auditor | Afectados | Proveedores |
|---|---|---|---|---|---|
| Recolección y actualización de datos | R | A | C | C | C |
| Verificación de licencias y atribución | R | A | C | I | C |
| Selección de objetivos éticos | C | A | R | C | I |
| Evaluación de sesgos y reproducibilidad | R | A | C | C | I |
| Revisión de riesgos residuales | C | A | R | C | I |
| Autorización de publicación o reutilización | R | A | C | I | C |
| Atención de reclamaciones y escalamiento | R | A | C | C | I |

R ejecuta, A aprueba, C es consultado, I es informado. Una aprobación por actividad y al menos un ejecutor. Para investigación el autor mantiene registros y el docente evalúa evidencia; una futura operación necesita nombramientos y revisión independiente. No atribuir al docente autoridad para licenciar datos ajenos.

## Reutilización

Consultar [aviso de procedencia](AVISO_REUTILIZACION.md). El inventario clasifica cada una de las 27 columnas de la muestra y cubre las de artists.csv. Se distingue licencia de la fuente, condiciones de acceso, transformaciones, privacidad y restricciones de finalidad. La atribución no sustituye permisos. La publicación de evidencia computacional no equivale a desplegar el servicio.

## Controles y revisión

No hay dictamen jurídico ni autorización comercial, de despliegue público ni de publicación de evidencia humana. Los controles técnicos se prueban sin red; no certifican hechos históricos o consentimiento. Para cambiar propósito o publicar nuevos artefactos, el responsable registra fuentes, fecha, versiones, permisos y límites, consulta afectados y proveedor si corresponde, exige revisión independiente y decide por escrito; si la evidencia es insuficiente, no amplía el uso. Gestionar reclamaciones y riesgos residuales en las tareas siguientes.

```bash
python side_b_governance.py --check
python -m unittest discover -s tests -v
```

La comprobación valida cobertura, responsables, clasificación, fuentes y límites. No consulta Internet automáticamente ni convierte un test exitoso en permiso jurídico. La interfaz presenta los mismos registros en modo lectura.
