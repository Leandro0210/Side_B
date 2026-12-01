# SIDE B — Supervisión, reclamaciones y escalamiento (v0.18)

## Alcance

Prototipo académico local, no canal público de atención. Un oyente, artista u otro afectado podría plantear una objeción mediante un supervisor humano; en esta versión solo el operador local autenticado por clave registra y consulta el expediente. No se afirma participación real, notificación, identidad verificada ni auditor independiente. No se han creado reclamaciones reales. Los roles corresponden a la matriz RACI propuesta.

## Clasificación y objetivos de revisión

| Categoría | Prioridad inicial | Objetivo de revisión propuesto |
|---|---|---:|
| Grabación ilustrativa incorrecta | Baja | 72 h |
| Género musical incorrecto | Media | 48 h |
| Exclusión injustificada por cupo | Media | 48 h |
| Posible sesgo sistemático | Alta | 24 h |
| Incumplimiento de licencias | Alta | 24 h |
| Exposición de información privada | Crítica | 4 h |
| Manipulación de registros de auditoría | Crítica | 4 h |

Los plazos son objetivos operativos propuestos, no SLA acordados ni obligaciones legales. Se computan desde registro o reapertura; no hay avisos automáticos. Prioridad expresa necesidad de revisión, no culpabilidad. Si el caso ordinario requiere revisión superior, escalar manualmente. Ante un incidente crítico detener la actividad afectada, preservar evidencia privada, avisar por medios acordados al responsable y auditor, determinar alcance y medidas antes de reanudar. No se automatiza el envío ni la suspensión.

## Estados y decisiones

- Registro ordinario → Pendiente; grave (alta/crítica) → Escalado.
- Pendiente → En revisión o Escalado. En revisión → Escalado o Resuelto (ordinario).
- Escalado → Resuelto, con evidencia y justificación de la decisión. Los roles de responsable y auditor requieren asignación real antes de operar fuera de la demo.
- Resuelto → Reabierto ante nueva evidencia o desacuerdo. Reabierto grave debe volver a Escalado; ordinario puede pasar a En revisión o Escalado.

La revisión exige una fuente de evidencia de una lista fija y motivo técnico de 10–400 caracteres; resolver exige un resultado explícito. La evidencia seleccionada es una declaración del operador, no verificación automática de su contenido. Comunicar la resolución y el identificador al afectado por un canal acordado y privado; si discrepa, permitir reapertura con motivo. Si es necesario intervenir sobre un artista, usar separadamente el mecanismo de supervisión existente y registrar la justificación. No se cambia el ranking por registrar, escalar o resolver. El cierre del expediente no equivale al cierre de un riesgo ni a autorización de despliegue.

## Privacidad e integridad

No hay formulario público, identidad del reclamante, contactos ni adjuntos. Contexto opcional: perfil, representación, política y MBID de artista del catálogo. La descripción técnica no debe incluir datos personales; se rechazan algunos patrones de contacto y caracteres peligrosos, pero no se garantiza detección de toda información privada. La clave local de supervisión (16+ caracteres) es obligatoria para leer/escribir. El registro JSON se guarda bajo `data/supervision/` (ignorado por Git). Cada evento incluye ID, fecha UTC, estado, evidencia, justificación y enlace HMAC con el anterior. Se comprueba la cadena antes de consultar o anexar y se escribe atómicamente. La clave no se guarda en los expedientes. Una instancia por proceso; no ejecutar varios escritores. No hay autenticación individual, cifrado de expedientes, respaldo externo ni detección garantizada de borrado total o truncamiento final. Custodiar archivos localmente y no compartirlos. Antes de usar casos reales, acordar responsables, finalidad, acceso, plazo de retención, canal de respuesta y revisión independiente. Al vencer la retención, aplicar el procedimiento privado acordado, con respaldo o eliminación controlada; no afirmar borrado histórico de Git.

## Reproducción

```bash
python side_b_complaints.py --check
python -m unittest discover -s tests -v
```

El CLI crea dos casos sintéticos en un directorio temporal, valida seis eventos y elimina el directorio al terminar. Las pruebas usan almacenamiento temporal, no el registro local real. La app no crea casos al iniciarse. La comprobación no concede permisos ni certifica resolución de daños.
