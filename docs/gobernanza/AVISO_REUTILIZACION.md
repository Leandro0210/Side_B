# SIDE B — Aviso de procedencia y reutilización (revisión 1 de diciembre de 2026)

## Fuentes y alcance

Catálogo histórico recogido el 5 de noviembre de 2026 (manifest.json), 72 artistas y 576 grabaciones. Metadatos de [MusicBrainz](https://musicbrainz.org/), aportados por su comunidad; conteos agregados de [ListenBrainz](https://listenbrainz.org/), ambos proyectos de MetaBrainz Foundation. SIDE B seleccionó, combinó y transformó campos; no existe afiliación o aprobación de los proveedores.

- **MusicBrainz, datos básicos:** CC0 1.0; nombres, identificadores, títulos, duraciones y otros metadatos básicos. [Licencia](https://musicbrainz.org/doc/About/Data_License) y [clasificación](https://musicbrainz.org/doc/MusicBrainz_Database).
- **MusicBrainz, datos suplementarios:** [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/); incluye asociaciones de género. Para los campos de género y las adaptaciones cubiertas, conservar atribución a MusicBrainz y colaboradores, enlace a la licencia, indicación de cambios, finalidad no comercial y misma licencia cuando corresponda. No se ofrece permiso comercial ni se amplían derechos ajenos. Para separar un subconjunto CC0, comprobar su procedencia campo a campo; la mezcla no es CC0 íntegramente.
- **ListenBrainz:** la declaración oficial [About](https://listenbrainz.org/about/) anuncia CC0 para datos de escucha y texto publicados. SIDE B consume exclusivamente conteos de escucha y oyentes únicos de [Popularity API](https://listenbrainz.readthedocs.io/en/latest/users/api/popularity.html); no hay licencia independiente del agregado confirmada en esa documentación. Mantener procedencia y consultar condiciones específicas antes de reutilización comercial. La página [Terms of Service](https://listenbrainz.org/terms-of-service/) exigió JavaScript y no se pudo revisar íntegramente; no afirmar verificación legal completa.
- La licencia del artículo, código o documentación propia no sustituye las condiciones de terceros. Los resultados científicos originales quedan intactos; no se autoriza explotación comercial del conjunto mezclado. No se incluyen permisos sobre audio, letras o portadas.

**Atribución sugerida para reutilización no comercial:** SIDE B, muestra obtenida el 05/11/2026 a partir de MusicBrainz (metadatos básicos CC0 1.0; etiquetas y asociaciones de género CC BY-NC-SA 3.0, comunidad MusicBrainz) y conteos agregados de ListenBrainz; selección, combinación y métricas por SIDE B. Indicar cambios adicionales y conservar enlaces a fuentes y licencias.

## Acceso a APIs

[MusicBrainz API](https://musicbrainz.org/doc/MusicBrainz_API) y [límites](https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting): identificación de aplicación y contacto, ritmo de hasta una solicitud por segundo; uso no comercial gratuito, consultar planes para comercial. [ListenBrainz API](https://listenbrainz.readthedocs.io/en/latest/users/api/index.html): HTTPS, User-Agent identificable, una llamada por segundo por aplicación, respetar cabeceras de cuota y reintentos. Usar contacto válido, no incluir credenciales en archivos. No realizar nueva extracción en esta revisión.

El recolector histórico ya tenía espera de MusicBrainz, caché y reintentos. Se incorpora prospectivamente espera entre llamadas a ListenBrainz (1,5 s) y respeto de reinicio cuando la cuota se agota, sin cambiar la muestra ni simular evidencia histórica. El control es para un cliente secuencial local; no certifica límites agregados de procesos paralelos. No se dispone de marcas de tiempo de todas las solicitudes históricas para demostrar cumplimiento retrospectivo. Antes de una nueva recolección, revisar términos y controles; no usar varios clientes para eludir límites.

## Privacidad y publicación

Los conteos no son historiales individuales ni equivalen a consentimiento de oyentes. Los nombres de artistas pueden identificar personas; limitar finalidad a auditoría musical y no cruzar datos para reidentificar, inferir atributos sensibles o publicar datos privados. Véase [MetaBrainz GDPR](https://metabrainz.org/gdpr) y [política local](../PRIVACIDAD_EXPLICABILIDAD.md). Las evidencias humanas retiradas, historiales locales y claves no se deben redistribuir; decidir custodia y retención en privado. El historial Git y copias externas no se han eliminado por esta revisión.

La revisión es documental, no asesoría jurídica ni autorización de uso comercial o despliegue público. Si un proveedor cambia términos, se amplía el propósito, se cambia el dataset o se reciben reclamaciones, el responsable debe detener la nueva difusión afectada y revisar condiciones, privacidad y atribución. Consultar a los proveedores ante incertidumbre.
