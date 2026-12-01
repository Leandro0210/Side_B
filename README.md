> **Repositorio público:** no añadir `.venv`, claves, respuestas individuales de participantes, historial de supervisión ni archivos `private/`. No distribuir esos datos en archivos públicos. El manuscrito académico está disponible en `docs/manuscrito/`.

# SIDE B — Auditoría ética de un recomendador musical

Proyecto final de **Aspectos Éticos y Sociales de la Inteligencia Artificial** — Ingeniería en Inteligencia Artificial, Universidad Católica Boliviana «San Pablo», sede Santa Cruz.

SIDE B permite investigar cómo el peso de la popularidad modifica la exposición de artistas, comparar cuatro políticas de recomendación y analizar sus riesgos éticos mediante una interfaz local en Gradio.

## Guía rápida para la evaluación docente

### Entregables

| Recurso | Acceso |
|---|---|
| Artículo científico (PDF) | [Abrir edición sin resultados humanos](docs/manuscrito/SIDE_B_Articulo_Cientifico_Revista_3i.pdf) |
| Notas de versión del manuscrito | [Documentación editorial](docs/manuscrito/README.md) |
| Dataset (576 grabaciones y 72 artistas) | [CSV](data/dataset_v1/side_b_dataset.csv) · [Diccionario](docs/DICCIONARIO_DATOS.md) |
| Resultados de las cuatro políticas | [Ablación](data/auditoria_v0_1/ablation_overall.csv) · [Por perfil](data/auditoria_v0_1/ablation_by_profile.csv) · [Robustez](data/robustez_v0_2/robustness_overall.csv) |
| Auditoría ética | [Dictamen](docs/informes/DICTAMEN_ETICO_V011.md) · [Matriz de riesgos](docs/matriz_riesgos.csv) · [Rúbrica](docs/informes/REVISION_FINAL_RUBRICA_V012.md) |
| Pruebas automatizadas | [GitHub Actions](https://github.com/Leandro0210/Side_B/actions) |

### 1. Instalar y ejecutar desde cero

Requisitos: Git, Python 3.12 (versión probada por CI), conexión a Internet para instalar dependencias y un navegador. No se necesitan cuentas externas ni claves API para ejecutar la demostración con el dataset incluido.

En Windows (PowerShell):

```powershell
git clone https://github.com/Leandro0210/Side_B.git
cd Side_B
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe app_gradio.py
```

En Linux/macOS, con Python 3.12 instalado:

```bash
git clone https://github.com/Leandro0210/Side_B.git
cd Side_B
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python app_gradio.py
```

Abrir **http://127.0.0.1:7860**. Detener con Ctrl+C. No activar el acceso público de Gradio.

### 2. Recorrido sugerido

1. En **Descubrir música**, elegir un género y consultar por qué aparecen los artistas.
2. En **Comparar algoritmos**, comparar A (25 % de popularidad) y C (5 %); consultar la distribución por terciles y la similitud de etiquetas. Explorar también B y D.
3. En **Auditoría ética**, revisar robustez, privacidad, riesgos y validación integral. La supervisión es de solo lectura salvo que se configure una clave local; su procedimiento está en [controles de seguridad](docs/informes/CONTROLES_ETICOS_SEGURIDAD.md).

### Representaciones: reproducir el artículo y la robustez

La interfaz inicia con **Artista + etiqueta de muestreo (paper)**. En **Auditoría ética**, cambia el selector de representación histórica: las tarjetas y el gráfico se actualizan juntos y la tabla comparativa conserva los dos escenarios. El agregado usa seis consultas fijas, Top-10 y no aplica bloqueos de supervisión.

| Representación | A: tercil alto | C: tercil alto | Reducción (pp) |
|---|---:|---:|---:|
| Artista + etiqueta de muestreo (paper) | 36/60 (60,00 %) | 18/60 (30,00 %) | 30,00 |
| Solo etiquetas del artista (robustez) | 34/59 (57,63 %) | 18/59 (30,51 %) | 27,12 |

La etiqueta de muestreo participa en el vector TF-IDF del primer modo, no verifica el género de la canción. Al retirarla, cambia la elegibilidad: en el perfil latino quedan nueve candidatos, sin relleno artificial. En Descubrir música y Comparar algoritmos se rotulan la representación, el perfil y el Top-K; cada pestaña mantiene su propio selector. Las listas de descubrimiento pueden aplicar decisiones locales, mientras la comparación experimental no las aplica. Fuente: [robustez histórica](data/robustez_v0_2/robustness_overall.csv).

### Exposición ponderada por posición

En **Auditoría ética → Exposición ponderada por posición**, selecciona la representación arriba y, opcionalmente, un perfil. El gráfico compara la proporción de puestos y la exposición ponderada del tercil alto; la tabla incluye los tres terciles. El peso de la posición r es 1/log₂(r+1); se reinicia por consulta y se normaliza por la suma de pesos. No mide atención observada ni demuestra equidad.

Reproducción sin modificar los rankings históricos: `python side_b_weighted_exposure.py --check`. Consulta [metodología y resultados](docs/informes/EXPOSICION_PONDERADA_V013.md).

### Distancia distributiva respecto a los elegibles

En **Auditoría ética → Distancia distributiva respecto a los elegibles**, selecciona representación y perfil. La distancia de variación total compara los tres terciles: D = 0,5 × suma de las diferencias absolutas entre exposición ponderada y proporción de candidatos elegibles. El agregado es la media de las seis distancias, no la distancia entre distribuciones promedio. B es la más próxima a esta referencia en ambos modos; no implica justicia universal ni un criterio acordado con los afectados.

Reproducción: `python side_b_distributive_distance.py --check`. Consulta [metodología y resultados](docs/informes/DISTANCIA_DISTRIBUTIVA_V014.md).

### Comparación de políticas según criterios de equidad

En **Auditoría ética → Comparación de políticas según criterios de equidad**, selecciona representación y criterio. Se muestran similitud textual, distancia distributiva, artistas distintos, exposición ponderada del tercil alto y puestos del tercil bajo. El análisis de dominancia identifica compromisos sin combinar métricas ni decidir automáticamente. B destaca en proporcionalidad y variedad, C en similitud y puestos bajos; el mínimo de exposición alta cambia de D (paper) a C (solo artista). Consulta [comparación y gobernanza](docs/informes/COMPARACION_ETICA_V015.md).

Reproducción: `python side_b_policy_comparison.py --check`.

### Explicabilidad individual del efecto de los cupos

En **Auditoría ética → Explicabilidad individual del efecto de los cupos**, selecciona representación, perfil, A/B o C/D, Top-K y artista (también no elegibles). Se comparan posiciones y puntuación compartida, ocupación previa del tercil, primera pasada y recuperación por relajación. Las trazas son de solo lectura, sin bloqueos locales. Consulta [metodología](docs/informes/EXPLICABILIDAD_CUPOS_V016.md). Reproducción: `python side_b_cap_explanation.py --check`. Para exportar los registros, añade `--out` con un directorio fuera del repositorio.

### Gobernanza y reutilización de datos

En **Auditoría ética → Gobernanza, stakeholders y reutilización de datos**, consulta actores, matriz RACI, procedencia por columna y límites de los controles. El catálogo combina metadatos básicos CC0 y etiquetas suplementarias de MusicBrainz CC BY-NC-SA 3.0, además de conteos agregados de ListenBrainz. No atribuir una licencia CC0 o CC BY 4.0 al dataset completo. Véase [aviso de datos y condiciones](docs/gobernanza/AVISO_REUTILIZACION.md) y [registro verificable](docs/gobernanza/registro_v017.json). El RACI es una propuesta, no evidencia de participación. Reproducción: `python side_b_governance.py --check`.

### Reclamaciones y escalamiento

En **Auditoría ética → Reclamaciones y escalamiento**, el supervisor local registra categorías y contexto opcional del catálogo; las prioridades altas y críticas se escalan al crear el expediente. Configura `SIDEB_REVIEW_TOKEN` (16+ caracteres) antes de iniciar la app. Cada consulta o acción exige la clave. El historial firmado se guarda en `data/supervision/reclamaciones.json` (ignorado por Git), separado del ranking. No introducir información privada ni crear casos reales para la defensa. El [protocolo](docs/gobernanza/RECLAMACIONES_V018.md) describe los plazos propuestos y límites. Verificación sintética aislada: `python side_b_complaints.py --check`.

### Riesgos residuales y criterios verificables

En **Auditoría ética → Privacidad, riesgos y límites del proyecto**, consulta la comparación inicial/residual y selecciona un riesgo para ver sus criterios de cierre. La referencia residual mantiene provisionalmente las prioridades iniciales: 11 abiertos, 5 altos, 22 criterios pendientes; no hay reducción cuantificada ni aceptación automática. Consulta [evaluación residual](docs/informes/RIESGOS_RESIDUALES_V019.md). Reproducción: `python side_b_residual_risks.py --check`.

### Regresión matemática independiente

En **Auditoría ética → Regresión matemática independiente · 476 posiciones**, ejecuta una reconstrucción con Python estándar de las dos representaciones y cuatro políticas. Se contrastan 48 escenarios, 476 posiciones, identidades, similitudes, scores, elegibilidad, terciles y relajación; el cotejo posterior con el motor incluye 992 candidatos elegibles (eventos consulta/política). No se modifican los archivos históricos. Consulta [metodología](docs/informes/REGRESION_INDEPENDIENTE_V020.md). Comando: `python side_b_independent_regression.py --check`; para exportar añade `--out ../side_b_regresion`.

### Entorno experimental congelado

`requirements.txt` conserva los rangos de dependencias directas; `requirements-lock.txt` fija 67 paquetes de referencia Linux y una dependencia condicional de Windows. Usa CPython 3.12 x64; referencia exacta 3.12.16. Desde un entorno virtual nuevo, instala el lock, ejecuta `python -m pip check`, `python side_b_environment.py --check` y la regresión independiente. El parche de Python diferente genera un aviso; `--strict-python` exige el parche exacto. El panel **Auditoría ética → Entorno experimental y versiones congeladas** muestra diferencias sin instalar nada. Consulta [procedimiento y límites](docs/informes/ENTORNO_REPRODUCIBLE_V021.md).

### Protocolo futuro de evaluación humana

La evidencia humana permanece retirada. `validacion_humana_side_b.py` v0.22 distingue valoración 1–5, NE, blanco y fila ausente; usa asignaciones previas y una clave congelada para definir denominadores, y exige la unión A/C completa para comparar pares. No muestra ni incorpora resultados humanos en Gradio. Solo se permite un estudio nuevo, privado y autorizado fuera del repositorio; no se reutilizan relatos retirados. Consulta [protocolo](docs/informes/PROTOCOLO_EVALUACION_V022.md). Comprobación exclusivamente sintética: `python validacion_humana_side_b.py check`.

### 3. Reproducir las comprobaciones

Desde la raíz, con el entorno virtual activado (PowerShell: `.\.venv\Scripts\Activate.ps1`; Linux/macOS: `source .venv/bin/activate`), ejecutar:

```bash
python -m pip check
python side_b_environment.py --check
python -m unittest discover -s tests -v
python verificar_evidencias.py
python validar_integral_side_b.py
python side_b_catalog_quality.py
python side_b_risk_register.py
python side_b_ethics_closure.py
python side_b_rubric_review.py
python side_b_weighted_exposure.py --check
python side_b_distributive_distance.py --check
python side_b_policy_comparison.py --check
python side_b_cap_explanation.py --check
python side_b_governance.py --check
python side_b_complaints.py --check
python side_b_residual_risks.py --check
python side_b_independent_regression.py --check
python validacion_humana_side_b.py check
python generar_figuras_paper.py --check
```

Si PowerShell impide activar el entorno, sustituir `python` por `.\.venv\Scripts\python.exe` en cada comando. La ausencia de una muestra privada opcional puede causar una prueba omitida; no se publican evaluaciones individuales. Las comprobaciones no requieren recolectar nuevamente el dataset.

### Resultado central y alcance

En seis perfiles con 60 puestos por política, A asigna 36/60 (60 %) al tercil alto y C 18/60 (30 %). Este cambio descriptivo de 30 puntos porcentuales no acredita satisfacción humana, justicia universal ni impacto social observado. El sistema es un prototipo académico local; no está autorizado para despliegue público. La evidencia humana exploratoria fue retirada de esta edición por no disponer de autorización verificable para su difusión.

---

## Abrir la aplicación

Desde PowerShell, en esta carpeta:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe app_gradio.py
```

Abre `http://127.0.0.1:7860` si el navegador no se abre automáticamente. Para cerrar el programa, vuelve a PowerShell y pulsa **Ctrl+C**. Es una aplicación local; **no se comparte en internet**.

Si ya tienes SIDE B con GitHub y las dependencias instaladas, detén Gradio y actualiza tu copia local de `master` con `git pull`. Esta etapa incorpora archivos adicionales a `app_gradio.py`; no basta con reemplazar solo la interfaz. Para esta versión se recomienda crear un entorno virtual nuevo con el lock (ver entorno experimental); no borres tu entorno anterior hasta verificar el nuevo.

## Navegación (tres pestañas)

1. **🎧 Descubrir música:** elige un estilo musical; explora artistas sin entrar en parámetros científicos. La opción predeterminada es el modelo C (menos peso de popularidad). Puedes cambiar al A para ver un ranking con mayor peso de popularidad.
2. **⚖️ Comparar algoritmos:** compara por defecto A frente a C. Muestra primero un gráfico y una explicación breve; las tablas técnicas quedan dentro de una sección desplegable.
3. **🔎 Auditoría ética:** resumen de resultados, evidencia y limitaciones. La evaluación humana, supervisión, robustez y riesgos están disponibles en secciones desplegables.

Los parámetros avanzados —políticas B/D, representación con etiqueta de muestreo y Top-K— siguen disponibles sin saturar la pantalla principal.

## Qué mide y qué no mide

- Catálogo fijo: **576 grabaciones / 72 artistas** de MusicBrainz, con indicadores de popularidad observada en ListenBrainz.
- El algoritmo recomienda **artistas**, y muestra una grabación **ilustrativa** de cada uno. **No reproduce audio** ni verifica automáticamente si esa grabación se puede escuchar. Desde v0.9, elige una alternativa del mismo artista cuando el registro histórico es claramente una introducción, anuncio, *skit* o fragmento no apto; si no hay alternativa, muestra «sin canción ilustrativa».
- A: 25 % de peso de popularidad; C: 5 %. Los otros modelos B/D añaden una restricción de exposición por grupo.
- Baja/media/alta significan **terciles de oyentes de esta muestra**. No indican qué artistas son emergentes ni equivalen a grupos protegidos.
- La similitud se calcula con etiquetas musicales, **no** con valoraciones verificadas de usuarios.
- No se difunden resultados de recepción humana; la evaluación se limita al experimento computacional.
- Las acciones de supervisión se registran aparte y solo modifican la **demostración** local, no los resultados científicos.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

La metodología, diccionario de datos y reportes anteriores se conservan en `docs/` y en los scripts de investigación.

## Control de supervisión local (v0.4)

La pestaña **🔎 Auditoría ética** incluye supervisión humana protegida, verificación de decisiones y matriz de riesgos.
La **edición está deshabilitada por defecto** hasta configurar `SIDEB_REVIEW_TOKEN` (16+ caracteres).
Lee `docs/informes/CONTROLES_ETICOS_SEGURIDAD.md` antes de crear decisiones reales de auditoría.

**IMPORTANTE:** si ya tienes un registro de decisiones de versiones anteriores sin firma HMAC, guárdalo aparte antes de actualizar; esta versión no lo acepta ni lo sobreescribe automáticamente. Mantén una única instancia local de SIDE B abierta.
El manuscrito académico basado en la plantilla Revista 3i está disponible en [`docs/manuscrito/`](docs/manuscrito/); la revisión editorial final se realiza por separado.

Comprueba que las evidencias del dataset y experimentos anteriores siguen intactas:

```powershell
.\.venv\Scripts\python.exe verificar_evidencias.py
```


## Privacidad y explicabilidad

En la pestaña Descubrir música se puede abrir «¿Por qué aparecen estos artistas?» para ver el desglose real de la puntuación. Ver [`docs/PRIVACIDAD_EXPLICABILIDAD.md`](docs/PRIVACIDAD_EXPLICABILIDAD.md) para limitaciones, tratamiento de respuestas y claves de auditoría. El sistema es **local**; no usar `share=True` ni publicarlo como un sitio sin otros controles.


## Validación integral local (v0.6)

Se añadió una comprobación reproducible del sistema que **no** sustituye una auditoría externa ni establece que un algoritmo sea justo:

```powershell
.\.venv\Scripts\python.exe validar_integral_side_b.py --out resultados_validacion
```

El diagnóstico comprueba SHA-256, reproduce **48 escenarios** de los cuatro modelos en seis perfiles y dos representaciones, verifica los desgloses de puntuación y simula una intervención humana autorizada en un directorio temporal. Comprueba los archivos **versionados** para evitar subir respuestas individuales si está disponible Git. En la pestaña **Auditoría ética → Validación integral reproducible** puedes ejecutarlo sin mostrar las tablas hasta solicitarlas.

**Evidencia humana retirada:** no se muestran resultados humanos en esta edición. El diagnóstico mantiene la validación humana como PENDIENTE; la retirada no acredita consentimiento ni autoriza despliegue público.

Resultados y límites: [`docs/informes/VALIDACION_INTEGRAL_V06.md`](docs/informes/VALIDACION_INTEGRAL_V06.md) y [`docs/informes/ESTUDIO_EXPLORATORIO_V08.md`](docs/informes/ESTUDIO_EXPLORATORIO_V08.md).


## Control de calidad del catálogo (v0.9)

SIDE B ya distingue el **artista recomendado** de su **grabación de ejemplo**. El nuevo control de metadatos identificó cinco ejemplos originales problemáticos; propone cuatro alternativas del mismo artista y deja uno sin canción visible en vez de enseñar un intervalo de concierto. Las recomendaciones A/B/C/D no cambian y las valoraciones históricas no se reinterpretan.

Reproducir la revisión sin alterar el dataset:

```powershell
.\.venv\Scripts\python.exe side_b_catalog_quality.py --out data/catalogo_v09/revision_ilustraciones.csv
```

El panel incluye los casos pendientes dentro de **Auditoría ética → Calidad del catálogo**. Consulta [la metodología y limitaciones](docs/informes/CALIDAD_CATALOGO_V09.md) antes de interpretar las canciones: los metadatos no sustituyen una escucha humana ni demuestran correspondencia de género.


## Riesgos éticos y mitigaciones (v0.10)

Se documentaron **11 riesgos** con prioridad cualitativa, responsables por rol, comprobaciones técnicas y tareas pendientes.
Desde Gradio abre **Auditoría ética → Privacidad, riesgos y límites** y pulsa **Verificar controles y tareas pendientes** para consultar el diagnóstico sin saturar la pantalla principal.

```powershell
.\.venv\Scripts\python.exe side_b_risk_register.py --out resultados_riesgos
```

El informe reproducible y la decisión de **no desplegar públicamente** están en [`docs/informes/MATRIZ_RIESGOS_MITIGACION_V010.md`](docs/informes/MATRIZ_RIESGOS_MITIGACION_V010.md). Ningún riesgo se considera eliminado automáticamente; se necesita evidencia humana y una revisión de gobernanza para reevaluar el despliegue.

## Revisión final de la rúbrica y recursos para el paper (v0.12)

Se contrastaron los **siete criterios del proyecto final de auditoría ética (100 puntos)** con las evidencias existentes. **Los siete tienen fuentes identificadas**, cuatro con apoyo técnico sólido y tres con requisitos pendientes. Esto **no predice la calificación** ni convierte un control técnico en una garantía de equidad.

Para comprobar la revisión, las figuras reproducibles y sus fuentes:

```powershell
.\.venv\Scripts\python.exe side_b_rubric_review.py
.\.venv\Scripts\python.exe generar_figuras_paper.py --check
```

- [Revisión final de rúbrica v0.12](docs/informes/REVISION_FINAL_RUBRICA_V012.md)
- [Plan de figuras y tablas del paper](docs/guias/PLAN_FIGURAS_TABLAS_PAPER.md)
- [Guía de formato Revista 3i](docs/guias/FORMATO_PAPER_REVISTA_3I.md)

**Manuscrito académico:** consulta las [notas de versión](docs/manuscrito/README.md). Las ediciones anteriores fueron retiradas del árbol vigente; el [PDF vigente sin resultados humanos](docs/manuscrito/SIDE_B_Articulo_Cientifico_Revista_3i.pdf) está disponible. No atribuir puntuaciones humanas ni afirmar consentimientos inexistentes.
