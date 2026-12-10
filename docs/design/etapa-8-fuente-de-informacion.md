# Diseño — Etapa 8: eco-py como fuente de información e insights

> Fecha: 2026-11-27 · Estado: **aprobado por el usuario (2026-11-30); revisado por `design-reviewer` (REVISE → cambios incorporados);
> 8a mergeada (PR #16); 8b detallado el 2026-12-02, revisado por `design-reviewer` (REVISE → cambios incorporados), aprobado por el usuario el mismo día e implementado el 2026-12-03 en `etapa-8b-descubrir`; 8c detallado el 2026-12-10 (`grill-me`), revisado por `design-reviewer` (REVISE → cambios incorporados) y aprobado por el usuario el mismo día** · Ramas `etapa-8a-python`,
> `etapa-8b-descubrir`, `etapa-8c-releases` (una rama, un commit y un PR por sub-etapa).
> Alcance y prioridades cerrados con el usuario (`grill-me`, 2026-11-27). Interfaces previas:
> `docs/design/etapa-4-librerias-y-comparador.md`. Vocabulario: módulo, interfaz, seam, adaptador
> (skill `codebase-design`).

## Cambios durante la implementación de 8a (2026-11-30)

- **Validación en `validate.py`**, no en `pipeline`: dos funciones puras, `check_peps(batch)` y
  `check_cycles(batch, expected, today)`, junto a las reglas de ClickPy. "Falta un ciclo" se exige solo para las
  versiones con ciclo completo en el YAML (`end_of_life` cargado). Así 2.0–2.5, que el YAML deja sin fin de
  soporte y que endoflife.date no tiene completas, no frenan la fuente.
- **`ingest --project`** (subconjunto para desarrollo) no corre la referencia, igual que `build` omite las cuotas en
  ese modo. La referencia corre en la ingesta completa y con `--only reference`.
- **La lista de PEPs** se muestra para todas las versiones del YAML, no solo 3.x: no cuesta nada más.
- **Texto plano en los destacados:** se prohíben `` ` ``, `<` y `>`. `[]` y `*` quedan, porque son sintaxis de
  Python (`Optional[int]`, `except*`) y el texto nunca se interpreta como Markdown.
- **Visual:** el usuario eligió la variante A ("anuario por versión") y la línea tenue bajo el título de la portada
  (vistas previas en `build/preview-etapa-8/`). Las versiones sin destacados van a una tabla "Versiones
  anteriores". Las fechas se muestran localizadas ("Nov 25, 2026" / "25 nov 2026") con `<time>`.
- **Primera captura** (2026-11-30): 749 PEPs y 23 ciclos, 22 KB en `data/raw/peps/` y `data/raw/endoflife/`.
  La segunda corrida no escribió nada.

## Cambios por la revisión (`design-reviewer`, 2026-11-27)

| # | Hallazgo | Cambio |
|---|---|---|
| Bloqueante | `runs/reference-<id>.json` rompía `build` (`Store.runs()` lo leía como `RunReport`) | El registro va en `runs/reference/`, con un test |
| Importante | Partir por año de captura reescribía todo cada 1 de enero; las tuplas con listas o nulos siempre daban "distinto" | `_Snapshot` aparte, vigencia global y valores canónicos; las series actuales no se tocan |
| Importante | "Consultados el" no se puede sacar de los Parquet | `reference_runs()`: última corrida `ok` por fuente |
| Importante | Una falla que dura quedaba invisible | Presupuesto de 7 días: `ingest` sale con 1 y `report` se pone en rojo |
| Importante | La fase de endoflife contradecía "el YAML manda" | El fin de soporte sale del YAML; endoflife solo aporta `bugfix_until` |
| Importante | Validación demasiado estricta con una versión nueva en el YAML | Solo se rechaza por problemas estructurales |
| Importante | El alcance del `try` no estaba definido | Errores esperados por fuente; los inesperados se registran y se relanzan; corre aunque ClickPy falle |
| Importante | El test sobre datos reales no podía correr en el PR | `ingest --only reference`, fixture puro y la deriva documentada |
| Importante | "El Parquet no cambia" no se había verificado | Test de esquema antes del refactor |
| Detalles | Limpieza de texto, `fullmatch`, enmienda del PRD sobre `full_name`, riesgo de contenido en 8b, tokens ilegibles, timeout, fecha que mueve la fase | Incorporados en cada sección |

## Objetivo

Hoy eco-py muestra cómo se mueve el ecosistema, pero no sirve para enterarse de **qué trae Python** ni de
**qué aparece de nuevo**. La Etapa 8 suma tres cosas, en este orden:

1. **8a, `/python/` como fuente de información** — qué agrega cada versión, con su fuente; último micro y
   fase de soporte; y, en la portada, hasta qué día llegan los datos.
2. **8b, Descubrir** — repos nuevos con Python como lenguaje principal que están ganando estrellas.
3. **8c, Releases recientes del catálogo** — versiones nuevas de las 500 librerías.

**Fuera de la Etapa 8:** seguridad (OSV / PyPA / GHSA), las 15 librerías con descargas previas, vistas
anuales con inicio de serie y el endurecimiento de la auditoría (siguen en el handoff).

## Resumen de decisiones (cerradas con el usuario)

| # | Decisión | Resultado |
|---|---|---|
| 1 | Orden | 8a (Python + fecha visible) → 8b (repos) → 8c (releases del catálogo). La "idea 3" se resuelve como las fuentes que alimentan a las otras |
| 2 | Contenido de novedades | **Híbrido:** destacados curados EN/ES con fuente obligatoria + lista automática de PEPs plegada |
| 3 | Versiones | Destacados para **3.10–3.15**; lista de PEPs para toda 3.x; la versión en desarrollo solo con PEPs aceptados |
| 4 | Ingesta de PEPs | **Diaria** dentro de `ecopy ingest`, append-only, solo cambios, último dato bueno si falla |
| 5 | Fecha visible | **Solo en la portada:** "datos hasta <as_of>". El pie no cambia |
| 6 | Criterio de "interesante" (8b) | Creados en los últimos 90 días, ordenados por estrellas; se guarda el conteo semanal para medir impulso después |
| 7 | Identidades (8b) | Cualquier dueño; se guarda solo lo del repo; `full_name` como **excepción documentada** |
| 8 | Filtros (8b) | `language:Python`, ≥50 estrellas, sin forks, archivados ni templates; top 50 en `/discover/`, 5 en la portada; lista de exclusión manual; marca "en el catálogo" |
| 9 | Ubicación (8b) | Página `/discover/` nueva con entrada en la navegación + bloque de 5 en la portada; descripciones sin traducir |
| 10 | Fuentes | Entran **PEPs, endoflife.date y búsqueda de GitHub**. Quedan fuera libraries.io, RSS de PyPI y Hugging Face; OSV/PyPA pasa a una etapa de seguridad |
| 11 | `python_releases.yaml` | **El YAML manda**; endoflife.date solo enriquece y avisa diferencias. Condición de cambio abajo |
| 12 | Releases del catálogo | Entran como **8c**, al final; la cadencia se decide en su diseño |

## Evidencia (medida el 2026-11-27)

| Pregunta | Resultado |
|---|---|
| API de PEPs | `https://peps.python.org/api/peps.json`: 200, 433 KB, 749 PEPs. Campos usados: `number`, `title`, `status`, `type`, `python_version`. Todas las `url` cumplen `https://peps.python.org/pep-NNNN/`, así que el enlace se arma desde `number` y la `url` no se guarda |
| PEPs Standards Track Final/Accepted por versión | 3.10 → 12 · 3.11 → 13 · 3.12 → 15 · 3.13 → 9 · 3.14 → 12 · 3.15 → 17. El 634 (`match`) figura en 3.10 |
| 3.16 (en desarrollo) | 29 PEPs la nombran: **1 Accepted** (828), 23 Draft, 2 Withdrawn, 1 Rejected, 1 Active (826, el calendario) |
| Rarezas del campo | `python_version` puede listar varias (`"2.7, 3.0"`, `"2.7.9, 3.4.3, 3.5"`); 15 títulos traen ``` `` ``` de RST; título más largo, 79 caracteres |
| Licencia de los PEPs | Pie del PEP 634: "placed in the public domain or under the CC0-1.0-Universal license, whichever is more permissive" |
| "What's New" | Licencia PSF v2 (`docs.python.org/3/license.html`). Anclas estables por encabezado (`#summary-release-highlights`, `#pep-649-pep-749-deferred-evaluation-of-annotations`). Solo se enlaza; no se copia texto |
| endoflife.date | `https://endoflife.date/api/v1/products/python/`: 200, 12 KB, 23 versiones (2.1–3.15). Por versión: `releaseDate`, `eoasFrom` (fin de bugfixes), `eolFrom`, `isMaintained`, `latest.name/date/link` (3.15.2, 2026-10-25), `custom.pep` (calendario). Repo bajo MIT; no encontré una licencia aparte para los datos |
| python.org | `robots.txt` solo bloquea crawlers puntuales (HTTrack, Nutch…) y dos rutas; sin `Crawl-delay`. No se scrapea nada de python.org en esta etapa |
| Búsqueda de GitHub | 30 consultas/min autenticado, aparte del límite primario; hasta 1.000 resultados por búsqueda, 100 por página. `GITHUB_TOKEN` en Actions: 1.000/h por repo (documentación vigente) |
| Candidatos para 8b | `language:Python created:>=2026-08-29 fork:false archived:false`: ≥20 → 10.994 · ≥50 → 5.707 · ≥100 → 2.302 · ≥200 → 1.133 |
| Presupuesto actual | Paso `stars` de los lunes: 18,4 de 25 min (corridas del 16 y 23 de noviembre) |
| OSV / PyPA / GHSA | `PyPI/all.zip` = 38,3 MB; API sin límites declarados; PyPA y GHSA CC-BY 4.0; OSV mezcla licencias por fuente |
| RSS de PyPI | `packages.xml` 39 ítems, `updates.xml` 100 ítems: una ventana de minutos |
| libraries.io | Clave obligatoria, 60/min; `libraries.io/terms` devolvió 403 |
| Hugging Face | Sin clave, 500 consultas cada 5 min; no es Python y el top de tendencias trae modelos "Uncensored" |

**Límites de la evidencia.** No leí los términos de servicio vigentes de PyPI (desde 2025-02-25) ni la
política de uso aceptable de GitHub: se revisan en el diseño de 8c y 8b, antes de escribir código. La licencia
de los *datos* de endoflife.date se asume la del repo (MIT); se atribuye igual.

---

## 8a — `/python/` como fuente de información

### Qué ve el lector

- **Por versión (3.10–3.15):** de 3 a 6 destacados curados. Cada uno lleva título y una línea en el idioma
  de la página, y un enlace "PEP NNN" o "What's New". Debajo, plegada (`<details>`, sin JS), la lista de
  PEPs Standards Track Final/Accepted de esa versión, con el título en inglés (`lang="en"` en la página ES).
- **Tabla de versiones:** suma **último micro** (con enlace a su página en python.org) y **fase**. El fin de
  soporte **sale siempre del YAML** (`end_of_life`, como hoy). endoflife.date solo aporta `bugfix_until`
  (`eoasFrom`), que separa "bugfix" de "solo seguridad" dentro de la ventana con soporte. La fase se calcula
  contra la **fecha del build** (UTC), no contra `as_of` de las descargas: si ClickPy se frena, la fase no
  debe congelarse con él.
- **Versión en desarrollo:** la siguiente a la más nueva del YAML (hoy 3.16), con la etiqueta "en desarrollo,
  puede cambiar". Lista sus PEPs Accepted (hoy solo el 828) y cuántos hay en borrador, sin listarlos.
- **Atribución:** "PEPs: peps.python.org (CC0) · Ciclo de vida: endoflife.date · consultados el <fecha>".
  La fecha es la de la **última corrida `ok` de cada fuente**, leída de `runs/reference/`. No sale de los
  Parquet, porque una corrida sin cambios no escribe filas.
- **Portada:** bajo el título, una línea tenue: "Datos hasta el 25 nov 2026". Si la corrida falló, manda el
  aviso existente. El diseño visual sale de `impeccable`, con opciones para el usuario antes de integrar.

### Datos

**`catalog/python_highlights.yaml`** (nuevo, curado; lo redacta el agente y lo revisa el usuario):

```yaml
# Fuente obligatoria: `pep` o `whatsnew` (ancla del "What's New" de esa versión).
highlights:
  - version: "3.10"
    source: {pep: 634}
    title: {en: "Structural pattern matching", es: "Coincidencia de patrones estructurales"}
    summary: {en: "...", es: "..."}
  - version: "3.11"
    source: {whatsnew: "faster-cpython"}
    ...
```

El enlace no se guarda: se arma con `https://peps.python.org/pep-{n:04d}/` o
`https://docs.python.org/3/whatsnew/{version}.html#{ancla}`. El ancla se valida con `fullmatch` de
`[a-z0-9-]+`, y la versión tiene que estar en `python_releases.yaml`. Título y resumen van en **texto
plano**: nada de RST ni Markdown en línea.

**Datasets nuevos en `data/raw/`** (append-only, procedencia por fila como los actuales):

| Dataset | Clave | Valores | Fuente |
|---|---|---|---|
| `peps` (en `data/raw/peps/peps/`) | `number` | `title`, `status`, `type`, `python_versions` (texto canónico: menores ordenados y unidos por coma, `"2.7,3.4,3.5"`) | `peps` |
| `python_cycles` (en `data/raw/endoflife/python_cycles/`) | `version` | `released`, `bugfix_until`, `eol`, `latest`, `latest_date`, `latest_url` (nulos permitidos) | `endoflife` |

No se guardan `authors`, `author_names`, `discussions_to`, `resolution` ni `url`. `latest_url` se valida con
`fullmatch` de `https://www\.python\.org/downloads/release/python-[0-9a-z]+/`; si no cumple, queda nulo.
Si un token de `python_version` no se puede leer como menor (`""`, `"3.x"`, nulo), se descarta ese token y
la fila queda; si no queda ningún token válido, `python_versions` queda vacío. Un PEP o ciclo que desaparece
de la fuente **sigue guardado** (append-only); la vista solo muestra lo que trae la última captura buena.

### Cambio en `store`: un tipo nuevo, `_Snapshot`

El `_Dataset` de hoy está pensado para series con fecha:
- Compara **un** valor entero (`_table` fija `int64`, store.py:143).
- Busca la versión vigente solo en las particiones de los años de las filas (store.py:172).
- Parte por la fecha de la fila (store.py:50).

Los PEPs y los ciclos no tienen fecha y traen varios campos de texto. Si se los partiera por año de captura
con la lógica actual, cada 1 de enero se reescribirían todas las filas como nuevas. Y si se comparan tuplas
contra lo que devuelve DuckDB, las listas y los nulos dan siempre "distinto".

**Propuesta:** un tipo interno aparte, `_Snapshot` (alternativa 1 del revisor), al lado de `_Dataset`:
- **Clave más valores tipados**, con nulos permitidos.
- **Vigencia global:** lee todas las particiones, que son chicas.
- **Partición por `run.captured_at.year`**, que se decide dentro de `append`.
- **Comparación sobre valores canónicos:** escalares y texto, sin listas.

Reutiliza `_write_new`, la procedencia por fila y `ImmutabilityError`. **Los cinco datasets actuales no se
tocan**, y las reglas de las series con fecha quedan como están. Aun así, antes del cambio se escribe un
test que fija el esquema (nombres, orden y tipos) de cada dataset actual contra un archivo real de
`data/raw/`, porque hoy ningún test lo fija. *Descartadas:*
- **Generalizar `_Dataset.value` a varias columnas:** obliga a tocar el camino de las series y a resolver los
  dos problemas de arriba.
- **Una columna `value_json`:** pierde los tipos y vuelve los archivos difíciles de auditar.
- **Un JSON por captura completa:** pierde la procedencia por fila y el "solo cambios".

### Ingesta: `ingest_reference`

```python
def ingest_reference(peps: PepIndex, cycles: EndOfLife, store: Store, *, now: datetime) -> ReferenceReport
```

- `_ingest` corre ClickPy y **después, siempre, la referencia**, aunque ClickPy haya fallado. Comparten el
  `httpx.Client`, pero la referencia lleva un timeout corto (30 s; hoy es 180 s, cli.py:93). Cada fuente es
  independiente: si una falla, la otra se guarda igual.
- **Errores:** por fuente se atrapan `SourceError` y los rechazos de validación, y quedan registrados. Una
  excepción inesperada (un `TypeError` al normalizar, por ejemplo) se registra como `internal_error`, se
  termina la otra fuente y **se relanza**, igual que pipeline.py:154-157. Así un bug no queda escondido.
- **No toca `RunReport` ni `SiteStatus`.** El registro va en **`data/runs/reference/<id>.json`**, en su propio
  directorio como `runs/stars/`. Hay que evitar `runs/<algo>.json`, porque `Store.runs()` lo leería como
  `RunReport` y rompería `build` con un `KeyError` que `main` no atrapa. Un test exige que, después de
  `record_reference_run`, `store.runs() == ()`. El lector `Store.reference_runs()` da, por fuente, la
  última corrida `ok`.
- **Presupuesto de antigüedad:** si la última corrida `ok` de una fuente tiene más de **7 días**, `ecopy
  ingest` sale con 1 y explica por qué. El paso ya tiene `continue-on-error: true` (update.yml:50), así que
  el build y el deploy siguen y el job `report` pone la corrida en rojo. Una falla que dura no queda invisible
  y **`update.yml` no se toca**. Una falla aislada solo deja `::warning`.
- **Validación antes de escribir**, en una función pura `validate_reference(batch) -> list[Problem]`. Una
  fuente se rechaza entera solo por problemas estructurales:
  - menos de 700 PEPs o menos de 20 ciclos;
  - claves repetidas;
  - `status` o `type` fuera del vocabulario conocido;
  - falta un ciclo para una versión que el YAML da por salida hace más de 30 días.

  Si en cambio falta una versión reciente (el usuario sumó 3.16 al YAML antes que endoflife.date), solo hay
  un aviso de `python_view`, y los demás ciclos se siguen actualizando.
- **Retroactividad:** no hay backfill. La primera corrida guarda el estado actual, y la historia de
  cambios (Accepted → Final, versión corregida) empieza ahí.

### YAML contra endoflife.date

Un módulo puro (`python_info.py`) arma la vista uniendo cuatro entradas: YAML + ciclos + PEPs + destacados.

- **Qué versiones existen** lo dice el YAML. Las métricas de adopción (`python_minor`) siguen sin depender
  de la red.
- **endoflife.date solo suma columnas:** último micro y `bugfix_until`. La salida y el fin de soporte
  siempre salen del YAML. Si endoflife.date trae una versión que el YAML no tiene, o una fecha de salida o
  de fin de soporte distinta, la vista lleva un aviso que `build` imprime como `::warning`. No se pisa nada:
  el usuario corrige el YAML.
- **Revisión fijada para octubre de 2027** (decisión del usuario, 2026-11-30), con la salida de 3.16. Ahí se
  evalúa si endoflife.date pasa a mandar, con estos criterios:
  - (a) el YAML quedó desactualizado frente a esa fuente;
  - (b) las métricas necesitan un campo que solo ella trae (p. ej. el fin de bugfixes);
  - (c) la estabilidad de la fuente: rechazos de validación en `runs/reference/`.

  Si se decide el cambio, va en una etapa propia, con su diseño. Medido el 2026-11-30: de 2.6 a 3.15 las
  fechas coinciden en las 18 versiones. endoflife.date trae 2.1–2.5 con fin de soporte (el YAML lo deja vacío)
  y le falta 2.0; la salida de 2.1 difiere en 2 días. Esos huecos históricos no cuentan como "desactualizado".

### Destacados contra la API

- Un destacado con `pep: N` exige que el PEP N exista y que su `python_versions` incluya la versión del
  destacado. Es el control que habría frenado el "match en 3.15".
- **Dónde corre:**
  1. En un test puro sobre un fixture grabado. Es el que se mide con mutaciones.
  2. En un test sobre los datos versionados (`data/raw/peps/peps/` + YAML), que falla en el PR que mete el
     error con un mensaje que nombra `python_highlights.yaml`.
  3. En `build`, como `::warning`.
- **Riesgo aceptado (deriva):** si un PEP cambia de versión después, el commit de datos del bot no corre CI
  (un push con `GITHUB_TOKEN` no dispara `ci.yml`). Ese día lo avisa `build`, y el siguiente PR humano ve el
  test 2 en rojo y su mensaje explica cómo corregir. Por eso `build` no se corta.
- **Primera captura en el PR:** se suma `ecopy ingest --only reference`. Corre solo la referencia, sin
  ClickPy ni `RunReport`, así la primera captura se genera, se revisa y entra en el mismo commit de 8a.
- Los enlaces al "What's New" no se pueden validar sin red: se verifican a mano al redactar (curl de cada
  ancla), y el resultado queda en el PR.

### Módulos

| Módulo | Cambio |
|---|---|
| `text.py` (nuevo, puro) | `clean_text(s, max_len)`: NFC, quita las categorías Unicode Cc y Cf (incluye los bidi como U+202E), recorta y rechaza el vacío. Lo usan los títulos de PEPs y, en 8b, las descripciones de repos |
| `sources/peps.py` (nuevo) | Adaptador `PepIndex.fetch() -> PepBatch`. Normaliza `python_version` a texto canónico (`"2.7.9, 3.4.3, 3.5"` → `"2.7,3.4,3.5"`). Quita los ``` `` ``` de RST y pasa el título por `clean_text` |
| `sources/endoflife.py` (nuevo) | Adaptador `EndOfLife.python() -> PythonCycleBatch` |
| `models.py` | `Pep`, `PepBatch`, `PythonCycle`, `PythonCycleBatch`, `ReferenceReport`, `PythonView` |
| `store.py` | `_Snapshot`; `peps()`, `python_cycles()`, `record_reference_run()`, `reference_runs()` |
| `pipeline.py` | `ingest_reference` y `validate_reference` (pura) |
| `catalog.py` | Carga y valida `python_highlights.yaml` |
| `python_info.py` (nuevo, puro) | `python_view(releases, cycles, peps, highlights, last_ok, today) -> PythonView`, con avisos |
| `cli.py` | `ingest` llama a `ingest_reference` (y `--only reference`); presupuesto de antigüedad; `build` arma `PythonView`, imprime avisos y pasa `as_of` a la portada |
| `site/` | `python.html`, `index.html`, `i18n.py`, `methodology.py` (fuentes nuevas y atribución) |

`site` sigue sin tocar `store`. El PRD dice que los modelos de vista los produce `metrics` (prd.md:119); se
corrige para incluir `python_info`.

### Tests (seams)

- **Contrato de adaptadores** con `httpx.MockTransport` y fixtures recortados de las respuestas reales:
  PEP con varias versiones, título con ``` `` ```, campos faltantes → `MalformedResponse`, HTTP 500 →
  `SourceError`.
- **`store`:**
  - El esquema de los cinco datasets actuales queda igual al de un archivo real; este test va primero.
  - En `_Snapshot`, una fila idéntica no se reescribe, tampoco con nulos.
  - Capturar en diciembre y volver a capturar lo mismo en enero no escribe nada.
  - Un cambio de `status` cuenta como corrección.
  - Después de `record_reference_run`, `store.runs() == ()`.
- **`ingest_reference`:**
  - Si una fuente falla, la otra se guarda.
  - Una validación rechazada no escribe.
  - Una excepción inesperada se registra y se relanza.
  - Corre aunque ClickPy falle.
  - `RunReport` y `SiteStatus` no cambian.
  - Presupuesto de antigüedad con `now` inyectado: 7 días dan 0, 8 días dan 1.
- **`validate_reference`, pura:** cada regla de rechazo; una versión reciente que falta no rechaza.
- **`python_view`, puro:**
  - Fase en los bordes: `bugfix_until` y `end_of_life` el mismo día que `today`.
  - El fin de soporte del YAML gana al de endoflife, que solo produce un aviso.
  - La versión en desarrollo sale del YAML.
  - Un destacado con PEP de otra versión produce un aviso.
- **Datos reales:** test de destacados contra `data/raw/peps/peps/`.
- **Sitio:** snapshots de `/python/` y de la portada en EN/ES; un título de PEP con `<script>` sale escapado;
  Chrome sin violaciones de CSP en claro y oscuro, con control positivo.
- Mutaciones sobre los tests nuevos (validación, cruce de destacados, fase de soporte, comparación de tuplas).

### Riesgos de 8a

- **El esfuerzo editorial:** 6 versiones × 3–6 destacados × 2 idiomas, más la revisión del usuario. Cada
  octubre hay que sumar la versión nueva. Queda en el handoff como paso anual de octubre.
- **Cambios en la API de PEPs:** la validación los frena y queda el último dato bueno. `/python/` muestra la
  fecha de la última corrida `ok`, y a los 7 días la corrida se pone en rojo.
- **Vocabulario estricto, a propósito:** un `status` nuevo en la API rechaza la fuente entera hasta que se
  agregue al vocabulario. Se prefiere fallar cerrado antes que mostrar estados sin traducir.
- **Tamaño del PR:** es el más grande hasta ahora (refactor de `store`, 2 adaptadores, 6 modelos, un módulo
  puro, CLI, 4 áreas del sitio y 18–36 destacados bilingües), pero sigue siendo un solo commit, como pide la
  regla. Orden interno:
  1. Test de esquema y `_Snapshot`, con la suite actual en verde.
  2. Adaptadores, `ingest_reference` y la primera captura revisada.
  3. `python_view` y el sitio.
  4. Contenido editorial. Lo redacto en paralelo desde el paso 1, para que tu revisión no frene lo mecánico.
- **Peso:** primera captura de unos 750 + 23 filas; después, solo cambios. Despreciable frente a los 7 MB actuales.

---

## 8b — Descubrir repos (detallado y aprobado el 2026-12-02)

### Cambios durante la implementación (2026-12-03)

- **Reserva de `search`: 2 consultas** (la de `core` sigue en 100). Una página que vuelve con
  `x-ratelimit-resource` desconocido no toca la cuota.
- **`DiscoverReport.kind`** (`search` o `prune`): una poda queda registrada pero no cuenta como búsqueda para
  el autocontrol de 7 días ni para el umbral de 10.
- **`discover_snapshot()` lanza `InvalidSnapshot`** en vez de devolver None ante un archivo inválido; `build`
  la atrapa, emite `::warning` y sigue sin la lista. Así se distingue "no hay lista" de "lista rota".
- **Días de calendario UTC** también para los 7 días (no solo para los 10): un cron que corre unos minutos
  antes no salta un día.
- **"Antigüedad"** se mide al día de la búsqueda, igual que las estrellas de la fila.
- **`Store.discover_stars()`** lee la serie por `repo_id`, para el impulso de más adelante.
- **Navegación en móvil:** con 5 entradas, "Descubrir" desbordaba 7 px a 390 px en español; la barra ahora
  baja de línea (`flex-wrap`) en vez de cortarse.
- **Prueba real** (sin token, 2026-12-04): 2 páginas, 200 candidatos, 3 fuera por edad y 4 por el tope de
  dueño, 50 elegidos, 7 con `NOASSERTION`; coincide con la evidencia de arriba.

Qué cambia respecto del alto nivel (decisiones 6 a 9 del resumen):
- Se piden **2 páginas, no 10**.
- El texto de los repos vive en una **instantánea que se reemplaza**, no en `raw` append-only.
- Se suman un **tope de 2 repos por dueño** y una **antigüedad mínima de 14 días**. El piso de forks se descarta: la
  evidencia muestra que no filtra nada.
- **Sin cron de jueves:** el paso corre en el cron diario y busca solo si la última búsqueda buena tiene 7 días o más
  (alternativa 1 del revisor).

### Cambios por la revisión (`design-reviewer`, 2026-12-02: REVISE)

| # | Hallazgo | Cambio |
|---|---|---|
| Bloqueante | Con token, `_check_allowance` corta la página 2: `_RESERVE = 100` contra el bucket `search` de 30 (github.py:18 y :113) | Cuota por `x-ratelimit-resource` (`core` y `search`), con reserva por recurso; tests con token |
| Bloqueante | `discover_weeks` con stars+forks no entra en `_Dataset` (un solo valor `int64`, store.py:58 y :203) | `discover_stars`: clave `repo_id` + `date`, valor `stars`, como `star_totals`, sin tocar `_Dataset`. Sin forks |
| Bloqueante | La excepción de `full_name` no está en el PRD (prd.md:104 y :226) | El PR de 8b enmienda el PRD y suma un test que prohíbe claves `owner`, `login`, `avatar`, `html_url` |
| Importante | Faltaba el orquestador | `pipeline.ingest_discover`, como `ingest_stars` e `ingest_reference` |
| Importante | Umbrales de antigüedad ambiguos, sin reintento ni plazo | Una constante en días de calendario UTC (10), paso diario con autocontrol, `timeout-minutes` y `--max-minutes` |
| Importante | "Exclusión en el día" sin mecanismo; `in_catalog` congelado | La vista filtra excluidos y calcula la marca en cada `build`; `ecopy discover --prune` |
| Importante | Sin dedupe entre páginas ni lista de campos requeridos | Dedupe por `repo_id`, tabla de campos, un reintento ante `incomplete_results`, JSON inválido → `MalformedResponse` |
| Importante | Se guardaban números de todos los candidatos, excluidos incluidos | `discover_stars` solo guarda los elegidos |
| Importante | Tests de workflow que se rompen y job `report` | Listados abajo |
| Detalles | Regex que acepta `..`, rótulo de `NOASSERTION`, contradicción sobre git, bucket de búsqueda, validar `latest.json` al leer, desempate, ventana en `select` | Incorporados en cada sección |

### Evidencia (medida el 2026-12-02, búsqueda sin token)

| Pregunta | Resultado |
|---|---|
| Candidatos | `language:Python created:>=2026-09-03 stars:>=50 fork:false archived:false`: **6.533** repos; `incomplete_results: false` |
| ¿La búsqueda trae `is_template` y `mirror_url`? | **Sí**, en cada ítem, junto a `disabled`, `visibility`, `fork`, `archived`, `license.spdx_id`, `topics`, `forks_count`, `pushed_at`. En los primeros 100: 2 templates, 0 mirrors, 0 deshabilitados |
| Calificadores | `template:false` **funciona** (6.533 → 6.520). `mirror:false` e `is:template` se **ignoran sin error** (mismo total): templates y mirrors se filtran también en código |
| Top 50 de hoy | Estrellas de 3.226 a 62.630 (mediana 5.338). Edad: mínimo 5 días, mediana 54; **3 con menos de 14 días** |
| Forks | Mínimo **100** en el top 50: un piso de forks (p. ej. 10) no saca a nadie. Descartado |
| Concentración por dueño | **Un mismo dueño tiene 6 de los 50** (7 de 100), todos con descripciones del tipo "Eleven free Claude skills that…". Con un tope de 2 por dueño salen 4 |
| Licencia | 0 sin licencia; 6 `NOASSERTION` (licencia propia o no detectada) |
| Descripciones | 1 vacía; **7 de 50 pasan los 200 caracteres** (máximo 295); 12 con caracteres no ASCII; 0 con URL |
| Topics | 16 repos sin topics; 0 topics fuera de `[a-z0-9-]{1,50}` |
| Actividad | 11 de 50 sin push en más de 30 días |
| Dueños | 40 cuentas personales y 10 organizaciones (medido para el riesgo; **no se guarda**) |

**Política de uso de GitHub** (leída el 2026-12-02; AUP sin fecha visible, términos y privacidad vigentes desde el
2026-04-27):
- La regla de scraping del AUP no aplica: *"Scraping does not refer to the collection of information through our API."*
  La API se rige por la sección H de los términos.
- Términos, sección H: *"Abuse or excessively frequent requests to GitHub via the API may result in the temporary or
  permanent suspension"*; prohíbe usar la API para spam o para vender datos personales, y compartir tokens para pasar
  los límites. 2 consultas por semana quedan muy lejos de eso.
- Términos, D.8: *"these Terms do not restrict lawful access to or use of the contents of public repositories by third
  parties"*. Ningún texto permite ni prohíbe de forma expresa una lista pública y no comercial de metadatos.
- AUP, sección 8: hay que responder *"promptly to complaints, removal requests"*. La privacidad de GitHub trata el
  nombre de usuario como dato personal: el dueño dentro de `full_name` es lo único sensible que se guarda, y un pedido
  de retiro se atiende.
- No es asesoramiento legal: es lo que dicen los textos.

### Qué ve el lector

- **`/discover/`** (EN/ES, entrada "Descubrir" en la navegación): tabla de hasta 50 repos con posición, nombre
  (`dueño/repo`, enlace a GitHub), descripción, estrellas, días desde su creación, licencia (SPDX; "otra / no
  identificada" para `NOASSERTION`; "sin licencia" para nulo), topics (como texto, sin enlace) y la marca "en el
  catálogo" si `full_name` está en `repos.yaml` (sin distinguir mayúsculas, calculada en cada `build`). Arriba: fecha de la búsqueda, el criterio en una línea y la nota **"Lista automática, no una
  recomendación: revisá el código antes de instalar nada"**.
- **Portada:** bloque con los 5 primeros, la misma nota corta y un enlace a `/discover/`.
- **Descripciones sin traducir**, marcadas `lang="en"` solo si no se puede saber el idioma: se usa `translate="no"`
  y ningún `lang` (no lo sabemos; mejor no afirmarlo).
- **Enlaces externos** con `rel="nofollow ugc noopener noreferrer"`: el sitio no les transfiere reputación.
- **Datos viejos:** si la instantánea tiene **10 días o más** (`DISCOVER_STALE_AFTER`, días de calendario UTC:
  `today - captured_at.date()`), la portada oculta el bloque y `/discover/` muestra un aviso con la fecha. La misma
  constante pone la corrida en rojo (abajo). Nunca se muestra una lista vieja sin decirlo.

### Fuente y filtros

```
GET /search/repositories
    ?q=language:Python created:>=<hoy−90d> stars:>=50 fork:false archived:false template:false
    &sort=stars&order=desc&per_page=100&page=1..2
```

- **2 consultas** (200 candidatos) alcanzan: en los primeros 100 los filtros sacan 2 templates, 4 por el tope de
  dueño y 3 por antigüedad. Si después de filtrar quedan menos de 50, se pide una página más, hasta 5 en total.
- La fecha `<hoy−90d>` se calcula en UTC desde `now` inyectado.
- **Filtros en código**, puros y en este orden: dedupe por `repo_id` (gana la primera aparición; entre páginas las
  estrellas cambian), `fork`, `archived`, `disabled`, `is_template`, `mirror_url` no nulo,
  `visibility != "public"`, `language != "Python"`, creado hace más de 90 días, exclusión manual, edad < 14 días,
  tope de 2 por dueño (sin distinguir mayúsculas). Orden **`(-stars, repo_id)`**, así el tope y el corte en 50 no
  dependen del orden de la API. Después, top 50.
- **Campos del ítem.** Requeridos y no nulos: `id`, `full_name`, `created_at`, `stargazers_count`, `fork`,
  `archived`, `disabled`, `is_template`, `visibility`, `topics` (lista). Pueden venir nulos: `description`,
  `license`, `mirror_url`, `language`. Un requerido que falta o cambia de tipo → `MalformedResponse` y la corrida no
  escribe.
- **`catalog/repos_excluded.yaml`:** `repo_id` (sobrevive a renombres) + `reason` + `full_name` como comentario
  legible. Se usa para pedidos de retiro y para lo que el usuario vea mal.

### Datos: números append-only, texto en una instantánea que se reemplaza

| Dónde | Qué | Por qué |
|---|---|---|
| `data/raw/github/discover_stars/` (`_Dataset` tal como está, igual que `star_totals`) | clave `repo_id` (`int64`) + `date` (día de captura); valor `stars`. **Solo los repos elegidos** (nunca excluidos, forks ni templates) | Solo números: los Parquet no guardan texto de terceros. Sirve para medir impulso más adelante. Procedencia por fila como hoy. Con clave por día, una corrida manual no pisa la anterior como "corrección" |
| `data/discover/latest.json` (fuera de `raw/`; se reemplaza en cada búsqueda buena, con `os.replace`) | `captured_at`, `run_id`, `source`, `query`; por repo: `repo_id`, `full_name`, `description`, `created_at`, `license`, `topics`, `stars` | Solo los 50 que se muestran. Nada derivado del catálogo: la marca "en el catálogo" y los excluidos se resuelven en `build` |
| `data/runs/discover/<id>.json` | Estado, consultas usadas, candidatos y cuántos sacó cada filtro (solo conteos, ningún `full_name`) | Igual que `runs/stars/`; `Store.runs()` no lo lee (el glob `runs/*.json` no es recursivo, store.py:449) |

- **Por qué la excepción a "append-only":** un pedido de retiro tiene que poder sacar el texto de `HEAD`, y en
  Parquet append-only eso es imposible sin romper la inmutabilidad. La procedencia se mantiene: todo el archivo sale
  de una captura, y `captured_at` + `run_id` lo unen con su registro. Los números que sí son historia van
  append-only en `discover_stars`. El docstring de `store.py` ("nunca reescribe") nombra la excepción, y un test
  exige que `write_discover_snapshot` nunca escriba bajo `raw/`.
- **Riesgo aceptado:** lo que estuvo en un `latest.json` queda en la historia de git. No se reescribe la historia
  (el bot commitea a `main` y rompería los clones). Lo dice la metodología: un pedido de retiro saca el repo del sitio
  y de `HEAD`, no de commits viejos.
- **Retiro en el día:** se agrega el `repo_id` a `repos_excluded.yaml`. El `build` siguiente ya no lo muestra
  (`discover_view` filtra excluidos). `ecopy discover --prune` reescribe `latest.json` sin los excluidos, sin red, y
  queda registrado en `runs/discover/`.
- **Limpieza del texto:**
  - Descripción: pasa por `clean_text(…, 200)` (`text.py` de 8a; quita Cc/Cf, incluidos los bidi) y se recorta con
    "…". Si queda vacía, el repo va sin descripción.
  - `full_name`: `fullmatch` de `[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}`, y además se rechazan los nombres `.` y
    `..`. Si no cumple, el repo se descarta.
  - Topics: `fullmatch` de `[a-z0-9-]{1,50}`, máximo 5.
  - Licencia: `spdx_id` con `fullmatch` de `[A-Za-z0-9.+-]{1,64}`, o nulo.
  - Enlace: se arma como `https://github.com/<full_name>`. La `html_url` no se guarda.
- **Validación también al leer:** `discover_snapshot()` vuelve a validar `latest.json` con el modelo y repite las
  reglas de limpieza, así una edición a mano no las saltea. Si el archivo es inválido, `build` emite `::warning` y lo
  trata como "sin instantánea", sin cortar el deploy.
- **Ningún dato del dueño:** ni `owner.*`, ni avatar, ni tipo, ni perfil. El dueño solo existe dentro de
  `full_name`. **El PR de 8b enmienda el PRD** (prd.md:104 y :226): el espacio de nombres del dueño dentro del
  `full_name` de un repo se permite (como ya pasa en `repos.yaml`); en 8b se guarda solo en `latest.json`, nunca en
  `raw/`, y hay un canal de retiro. Las identidades de personas (stargazers, contribuidores, perfiles, avatares)
  siguen prohibidas. Un test recorre las claves de `latest.json` y de `discover_stars` y falla si aparece `owner`,
  `login`, `avatar` o `html_url`.

### Cadencia, workflow y token

- **Paso diario con autocontrol** (alternativa 1 del revisor): `ecopy discover` va en el cron diario, después de
  `ingest` y antes de `build`. Si la última corrida `ok` tiene menos de **7 días**, sale con 0 sin consultar nada.
  Así, una falla se reintenta al día siguiente y no a la semana; no hay tercer cron ni una segunda ingesta de ClickPy.
  En contra: el token llega todos los días a ese paso, y el día de la semana de la lista no es fijo.
- **Workflow:** paso `id: discover` con `GITHUB_TOKEN: ${{ github.token }}` solo ahí, `continue-on-error: true`,
  `timeout-minutes: 5` y `ecopy discover --max-minutes 3`, que pasa el plazo a `GitHub` (`_wait_or_raise` puede
  dormir 60+120+240 s). Input `discover` para forzarlo a mano (ignora los 7 días). `outputs.discover:
  ${{ steps.discover.outcome }}`, `needs.update.outputs.discover == 'failure'` en `report.if` y la variable en su
  `echo`. Se actualiza el comentario de cabecera (update.yml:1-3). **Sin permisos nuevos** (el job ya tiene
  `contents: write`) y **sin acciones nuevas**.
- **Cuota:** la búsqueda usa su propio bucket (`search`, 30 por minuto), no los 1.000/h de `core`. `GitHub` lleva la
  cuota restante **por recurso** (`x-ratelimit-resource`), con reserva por recurso; así `stars` y `discover` no
  compiten aunque se corran a mano el mismo día.
- **Fallas:**
  - `incomplete_results: true` → un reintento; si sigue, la corrida falla.
  - Consulta rechazada, `RateLimited`, `BudgetExhausted`, `MalformedResponse` o menos de 50 repos después de 5
    páginas → no se escribe nada, queda el `latest.json` anterior y el registro dice por qué.
  - Una falla aislada sale con 0 y `::warning`, como la referencia de 8a.
  - **10 días o más** sin una corrida `ok` (`DISCOVER_STALE_AFTER`, la misma constante de la vista) → sale con 1 y
    `report` se pone en rojo. Sin ninguna corrida `ok`, se cuenta desde el primer intento, como `stale_sources`.
    Con el paso diario, eso pasa a los 3 días de fallas seguidas después de que la lista cumple 7.
- **Orden de escritura** (en `ingest_discover`): juntar todas las páginas → `select` → validar → `append` en
  `discover_stars` → reemplazo atómico de `latest.json` → `record_discover_run`. Si falla el reemplazo, el registro
  dice `failed`; los números ya guardados son historia válida. Una excepción inesperada se registra como
  `internal_error` y se relanza (como pipeline.py:154-157).

### Módulos

| Módulo | Cambio |
|---|---|
| `sources/github.py` | `GitHub.search_repositories(query, page) -> SearchPage` (adaptador). Cuota por recurso y reserva por recurso; `ValueError`/`KeyError` al leer → `MalformedResponse`. Valida la forma del ítem; no filtra |
| `discover.py` (nuevo, puro) | `select(candidates, *, excluded, now, limit=50, per_owner=2, min_age_days=14, window_days=90) -> Selection` (elegidos + conteo por filtro) y `query(now)`. Toda la política vive acá |
| `pipeline.py` | `ingest_discover(source, store, *, excluded, now, max_pages=5) -> DiscoverReport`: páginas, reintento, `select`, orden de escritura, errores |
| `models.py` | `RepoCandidate`, `SearchPage`, `DiscoveredRepo`, `DiscoverSnapshot`, `DiscoverReport`, `DiscoverView` |
| `store.py` | dataset `discover_stars`; `write_discover_snapshot()`, `discover_snapshot()`, `record_discover_run()`, `discover_runs()`; docstring con la excepción |
| `catalog.py` | Carga y valida `repos_excluded.yaml` (`repo_id` entero, sin repetidos, `reason` obligatorio) |
| `metrics.py` | `discover_view(snapshot, *, excluded, catalog_repos, today) -> DiscoverView`: filtra excluidos, marca "en el catálogo", top 50, top 5 y aviso por antigüedad. Depende solo de la instantánea |
| `cli.py` | `ecopy discover [--max-pages 5] [--max-minutes 3] [--force] [--prune]`; atrapa los errores de GitHub; `build` arma `DiscoverView` si hay instantánea válida (y en modo `--project`, sin catálogo, la omite) |
| `site/` | `discover.html`, bloque en `index.html`, navegación, `i18n.py`, `methodology.py` (fuente, criterio, nota, pedidos de retiro y lo que queda en git) |
| `.github/workflows/update.yml` | paso diario `discover`, input, salida y `report` |
| `docs/prd.md` | enmienda de `full_name` (historia 46 y "fuera de alcance") |

`site` sigue sin tocar `store`. `discover.py` no hace I/O: recibe candidatos y devuelve la selección.

### Tests (seams)

- **Contrato del adaptador** (`httpx.MockTransport`, fixture recortado de la respuesta real del 2026-12-02):
  - ítem completo; ítem sin `is_template` → `MalformedResponse`; JSON inválido → `MalformedResponse`;
  - 422 → `SourceError`;
  - **con token**, `x-ratelimit-resource: search` y `remaining: 29`: salen dos páginas;
  - `remaining: 0` con `reset` → `RateLimited`;
  - `stars` sigue respetando su reserva de `core`.
- **`select` y `query`, puros:**
  - cada filtro por separado (dedupe, fork, archivado, deshabilitado, template, mirror, no público, otro lenguaje,
    más de 90 días, excluido, 13 contra 14 días);
  - tope por dueño que conserva los de más estrellas y no distingue mayúsculas; desempate por `repo_id`; corte en 50;
    conteo por filtro;
  - `query(now)` con la fecha UTC en el borde de medianoche;
  - propiedad (Hypothesis): nunca más de 2 por dueño ni más de `limit`, todo lo elegido pasa todos los filtros, y el
    resultado no depende del orden de entrada.
- **Limpieza:** descripción con U+202E, con 295 caracteres y vacía; `full_name` con `/` de más, `.` y `..`; topic
  inválido descartado; licencia `NOASSERTION` y nula, con su rótulo.
- **`ingest_discover`:** 1, 2 y 5 páginas; `incomplete_results` que se recupera al reintentar y que no se recupera;
  `RateLimited` en la página 2 no escribe; falla al reemplazar la instantánea después del `append` → `failed`;
  excepción inesperada registrada y relanzada; un excluido no genera fila en `discover_stars`.
- **`store`:** `discover_stars` repetido el mismo día no escribe; `latest.json` se reemplaza entero y nunca bajo
  `raw/`; después de `record_discover_run`, `store.runs() == ()`; `latest.json` malformado → "sin instantánea"; el
  test de esquema de 8a suma `discover_stars`; claves prohibidas (`owner`, `login`, `avatar`, `html_url`).
- **CLI:** sin token sale con error claro; con la última corrida `ok` de hace 6 días no consulta y con 7 sí;
  `--force` consulta igual; 9 días dan 0 y 10 dan 1 (`now` inyectado); sin ninguna corrida `ok`, cuenta desde el
  primer intento; `--prune` saca un excluido del JSON sin red; `--max-minutes` corta.
- **Workflow** (`tests/test_workflows.py`): el paso `discover` existe, va después de `ingest` y antes de `build`,
  tiene el token solo ahí, `timeout-minutes` mayor que `--max-minutes`, su `outcome` en `outputs` y en `report`;
  acciones por SHA y permisos sin cambios. Se actualiza `holders == {"Commit de datos", "stars"}`
  (test_workflows.py:168) para sumar `discover`; los dos crons no cambian (:91-92).
- **Sitio:** snapshots de `/discover/` y de la portada EN/ES; descripción con `<script>` sale escapada; enlaces con
  `rel="nofollow ugc noopener noreferrer"`; sin instantánea no hay entrada en la navegación ni bloque; instantánea de
  10 días → bloque oculto y aviso; excluir un id ya presente lo saca del HTML sin búsqueda nueva; la marca "en el
  catálogo" sigue a `repos.yaml`. Chrome sin violaciones de CSP en claro y oscuro, con control positivo.
- Mutaciones sobre `select`, la limpieza, la cuota por recurso, el autocontrol de 7 días, el umbral de 10 y la
  condición del workflow.

### Riesgos de 8b

- **Contenido malicioso o inflado:** la antigüedad mínima, el tope por dueño, la nota y `nofollow ugc` bajan el
  riesgo pero no lo eliminan; estrellas compradas no se detectan en una semana. La lista de exclusión actúa en el
  `build` siguiente. Más adelante, el impulso sobre `discover_stars` puede marcar saltos raros.
- **Pedidos de retiro** (decidido por el usuario, 2026-12-02): un issue en `AndresPampa/ecopy` con la etiqueta
  `retiro`, publicado en la metodología. El flujo del proyecto no usa issues para el trabajo, pero sirve como buzón
  público y no expone una dirección de correo.
- **Cambios en la búsqueda de GitHub:** un campo que falta rechaza la corrida y queda la lista anterior, con aviso a
  los 10 días.
- **Texto de terceros en la historia de git:** aceptado y documentado (arriba).
- **Tamaño:** `latest.json` de unos 30 KB; `discover_stars`, unas 50 filas por semana en Parquet (unos KB).
- **Tamaño del PR:** adaptador, módulo puro, orquestador, store, catálogo, vista, CLI, workflow, sitio y PRD. Orden
  interno: (1) cuota por recurso en `GitHub` con los tests de `stars` en verde; (2) `select` y limpieza; (3) store e
  `ingest_discover`; (4) CLI y workflow; (5) vista y sitio; (6) PRD y metodología.

---

## 8c — Releases recientes del catálogo (detallado el 2026-12-10)

> Alcance cerrado con el usuario (`grill-me`, 2026-12-10, 10 decisiones). Revisado por `design-reviewer` el mismo día
> (REVISE → cambios incorporados). Rama `etapa-8c-releases`.

### Cambios por la revisión (`design-reviewer`, 2026-12-10: REVISE)

| # | Hallazgo | Cambio |
|---|---|---|
| Bloqueante | Una versión **borrada** sale del feed, no se vuelve a consultar y quedaba publicada con enlace roto | Se consulta feed ∪ filas del store en la ventana. Un 404 se guarda como estado: columna `status` (`available`, `yanked`, `removed`, nulo) en lugar de `yanked` |
| Importante | `ReleaseRow`, `releases_view` y `BrowseView.releases` ya existen (releases de CPython) | Nombres nuevos: `PackageRelease`, `PackageReleaseBatch`, `recent_releases_view`, `Store.package_releases()` |
| Importante | `today` desde la última corrida hacía que `stale` nunca se active | Dos fechas: `window_end` (de los datos) y `today` (reloj del build, como Descubrir). Una sola `in_window()` para ingesta y vista |
| Importante | `backfill` decidido por corrida marcaba mal una librería nueva o que falló el primer día | Por proyecto, con dos `append` e ids distintos |
| Importante | DuckDB no devuelve `TIMESTAMPTZ` sin `pytz` (verificado: falla aun con `SET TimeZone='UTC'`) | `uploaded_at` se lee como `epoch_us(...)` y se arma en UTC en Python |
| Importante | `--only releases` en `choices` correría ClickPy (cli.py:139); un error relanzado en la referencia salteaba releases | Despacho explícito en `_ingest`; releases corre en un `finally` y el error se relanza al final |
| Importante | El tope de 1 MB no se cumple con `client.get` (baja todo) | `client.stream` contando bytes descomprimidos; tope también en el JSON por versión |
| Importante | 45 min de job con estrellas los lunes: poco margen | `deadline` de 6 min y job a 55 min, con un test que fija la suma |
| Importante | Fallas del JSON por versión no contaban: retiradas sin detectar en silencio | Entran en el 5 % (`status_failed`) |
| Menores | Fechas sin zona, versiones repetidas en el feed, `..` en la URL, umbral "≥ 3" contra "más de 3", `DOCTYPE`, URL en la vista, `--project` | Ver cada sección |

### Implementación (2026-12-10, rama `etapa-8c-releases`)

- **Corrida real** contra PyPI sobre una copia de `data/`: 500 librerías, 717 pedidos en 46 s, 17.859 versiones
  (`backfill`), 217 estados consultados, 0 fallas; el Parquet pesa 188 KB. La segunda corrida no escribió nada.
  El build dio 160 versiones en la ventana (88 parches, 62 menores, 9 por fecha, 1 mayor).
- **Lista CalVer** (14, con un script sobre los 500 feeds: el primer número coincide con el año de subida):
  aiofiles, argon2-cffi, attrs, black, cattrs, django-filter, gevent, mysql-connector-python, packaging, pip,
  pycountry, pyopenssl, sanic, structlog. Descartadas a mano: gunicorn (27.0 en 2026), keyring, pyarrow,
  readme-renderer.
- **Desvíos menores:** el bloque de la portada muestra **una versión por librería** (la más nueva entre sus
  mayores y menores), para que una librería activa no ocupe varios lugares. `ingest_releases` recibe además un
  `clock` inyectable (para probar el `deadline`) y el adaptador cuenta `requests` e `invalid_versions`.
- **Mutaciones:** 26 de 26 en rojo. La del rechazo de `DOCTYPE` sobrevivió al principio (expat ya cortaba los
  tres casos del test) y se sumó un feed válido con `DOCTYPE`.

### Decisiones (cerradas con el usuario)

| # | Decisión | Resultado |
|---|---|---|
| 1 | Fuente | **RSS por proyecto** de PyPI para detectar versiones; **JSON de cada versión** dentro de la ventana para saber si fue retirada. Descartadas: Index API, clave `releases` y ClickPy |
| 2 | Cadencia | **Diaria**, dentro de `ecopy ingest`, después de ClickPy y de la referencia, independiente de las dos |
| 3 | Qué entra | Lista: **solo estables** de los últimos 7 días. Ficha: la última pre-release, plegada, si es más nueva que la última estable. Las retiradas no se muestran en ningún lado |
| 4 | Dónde | Página **`/releases/`** EN/ES, **bloque de 5** en la portada y **"Última versión"** en la ficha. **Sin entrada en la navegación** |
| 5 | Tipo de cambio | Contra la estable más alta anterior (PEP 440): mayor, menor, parche. **Por fecha** si el primer número es ≥ 2000 o si el catálogo dice `versioning: calver`. Ilegible: "—" |
| 6 | Guardado | `raw/pypi/releases/`, append-only, procedencia por fila. **Sin historial completo**: la primera captura de cada librería es `backfill` |
| 7 | Retiradas | Las versiones dentro de la ventana (del feed o ya guardadas) se **vuelven a consultar a diario**; las borradas también se detectan |
| 8 | Fallas | Por librería. Corrida **parcial** si fallan más del **5 %**; `ingest` sale con 1 con **más de 3 días** sin una corrida buena |
| 9 | Módulos | `sources/pypi.py`, `releases.py` (puro), `pipeline.ingest_releases`, `store`, `catalog`, `metrics`, `site`. Sin ETag entre corridas |
| 10 | Seguridad | Solo versión, fecha y si fue retirada. User-Agent con la URL del repo. Atribución a PyPI |

**Un cambio respecto de lo hablado:** la etiqueta "primera" se cae. El RSS trae como mucho 40 versiones, así que no
sabemos si una librería ya tenía estables antes (378 de 500 feeds están llenos). En 7 días no hubo ninguna "primera"
y las 500 librerías llevan años en PyPI: sin una estable anterior conocida, la versión sale con "—".

### Evidencia (medida el 2026-12-10, sobre las 500 del catálogo)

| Pregunta | Resultado |
|---|---|
| RSS por proyecto | 500 pedidos en serie en 91 s, 5,3 MB en total (mediana 11 KB, máximo 22 KB). Hasta 40 ítems; 378 feeds llenos |
| Index API JSON (PEP 691) | 500 pedidos en 34 s, **249 MB** (mediana 99 KB, p95 2,4 MB, máximo 9,9 MB). ETag y `X-PyPI-Last-Serial` en todas; con `If-None-Match`, 50 de 50 dan 304 |
| RSS contra Index API | Mismas versiones en 1 día (50) y 7 días (211). En 30 días, 771 contra 800 (el tope de 40) |
| Volumen | 7 días: 211 versiones en 97 librerías; 60 pre-releases o dev; 1 mayor, 64 menores, 85 parches. 30 días: 800 en 199 librerías, 1 retirada |
| Más activas (7 días) | litellm 15, pulumi 9, yt-dlp 7, reflex 6, tox 6 |
| Versiones fuera de PEP 440 | 103 en los historiales, todas viejas (por ejemplo, `1.0beta5prerelease`) |
| ¿El RSS muestra las retiradas? | **Sí:** spaCy 3.8.20 figura en el feed y su JSON dice `yanked: true` |
| ClickPy `pypi.projects` | 409 de 800 versiones de 30 días (140 de 199 librerías); **litellm no tiene ninguna fila** |
| Datos personales | **Cada ítem del RSS trae `<author>` con un email.** El JSON por versión trae `author_email`, `maintainer_email` y el README (75 KB en sqlparse) |
| Documentación de la API (docs.pypi.org/api) | "For periodically checking for new packages or updates to existing packages, use our RSS feeds." La clave `releases` de `/pypi/<p>/json` está **deprecada**. "Try not to make a lot of requests (thousands) in a short amount of time (minutes)." Pide un User-Agent que identifique al cliente. Sin límites declarados en el borde |
| Términos (vigentes desde el 2025-02-25) y AUP (2025-02-13) | Suspensión por "abuse or excessively frequent requests"; prohíben usar los datos para spam y exigen cumplir la política de privacidad de la PSF. Nada restringe reusar nombres, versiones y fechas. La AUP aclara que la API no es "scraping" |

### Qué ve el lector

- **`/releases/`** (EN/ES): "Versiones publicadas del <desde> al <hasta>, según PyPI al <fecha de captura>". Tabla
  agrupada por día, de la más nueva a la más vieja: librería (enlace a su ficha), versión, tipo de cambio, categoría y
  enlace a PyPI. Unas 150 filas, sin JS. Sin versiones en la ventana: una línea que lo dice.
- **Portada:** bloque "Releases recientes" debajo del de Descubrir: 5 versiones mayores o menores de la ventana, las
  de las librerías con más descargas en los últimos 30 días (desempate: la más reciente), y enlace "Ver todas". Si
  no hay 5, las que haya; si no hay ninguna, el bloque no sale.
- **Ficha:** "Última versión: 2.8.0 · 3 dic 2026 · menor" con enlace a PyPI. Debajo, plegada, "Pre-release: 3.0.0rc1 ·
  5 dic 2026" si es más nueva que la última estable.
- **Antigüedad:** con la última corrida buena de más de 3 días (contra el reloj del build), `/releases/` lo avisa
  arriba y la portada oculta el bloque, como Descubrir a los 10 días.
- **Metodología:** fuente (RSS y JSON de PyPI), ventana de 7 días, qué se excluye (pre-releases de la lista,
  retiradas y borradas), cómo se clasifica (incluido "por fecha") y el límite de que una versión retirada o borrada
  después de salir de la ventana no se detecta.

### Fuente: `sources/pypi.py`

```python
class PyPI:
    def releases_feed(self, project: str) -> tuple[FeedEntry, ...]   # (versión, publicada)
    def version_status(self, project: str, version: str) -> VersionStatus  # available | yanked | removed
    def first_upload(self, project: str) -> date | None                 # sin cambios (catalog starts)
```

- **`releases_feed`:** `GET https://pypi.org/rss/project/<quote(project, safe='')>/releases.xml`. De cada `<item>` se
  leen **solo** `<title>` (la versión) y `<pubDate>`. `parsedate_to_datetime` devuelve sin zona cuando dice `-0000`:
  se fija UTC explícito y se exige que la zona sea UTC. `<author>`, `<description>` y `<link>` no se leen. Si el feed
  repite una versión, queda la de fecha más vieja (así `_append_snapshot` no recibe dos filas con la misma clave).
  404 → `ProjectNotFound` (subclase de `SourceError`); otro status o error de red → `SourceError`; XML inválido, ítem
  sin título o fecha ilegible → `MalformedResponse`.
- **XML:** `xml.etree.ElementTree` de la librería estándar. Un cuerpo con `<!DOCTYPE` se rechaza antes de parsear (el
  feed real no lo trae), así no hay entidades que expandir. Además, expat ≥ 2.4.1 corta la expansión: un test exige
  `pyexpat.version_info >= (2, 4, 1)` en el Python que usa uv (local, 2.8.5), y otro que un "billion laughs" y una
  entidad externa dan `MalformedResponse` en menos de 1 s.
- **Tope de tamaño:** `client.stream(...)` + `iter_bytes()`, contando bytes ya descomprimidos (corta también una
  bomba gzip) y abortando al pasar el tope: 1 MB para el feed (el mayor medido, 22 KB) y 5 MB para el JSON por
  versión (trae el README). `Content-Length` sola no alcanza.
- **`version_status`:** `GET https://pypi.org/pypi/<quote(project, safe='')>/<quote(version, safe='')>/json`. Se
  lee solo `info.yanked` (bool estricto, `type(...) is bool`) → `available` o `yanked`. **Un 404 es un dato:**
  `removed` (la versión se borró de PyPI). `yanked_reason`, autor, emails y README no se leen.
- **Versión:** el título pasa por `clean_version()` (puro, en `releases.py`): `fullmatch` de
  `[A-Za-z0-9][A-Za-z0-9._+!-]{0,63}` (empieza alfanumérico: nunca `.` ni `..` en la URL). Si no cumple, el ítem se descarta y cuenta en el registro (`invalid_versions`). No se exige
  PEP 440 para guardar: una versión legacy válida en PyPI existe igual; solo se queda sin tipo.
- **Cliente:** `httpx.Client` compartido con `ingest`, timeout de 30 s por pedido (`REFERENCE_TIMEOUT`) y User-Agent
  **`ecopy (+https://github.com/AndresPampa/ecopy)`**. Hoy solo `github.py` manda User-Agent (`"ecopy"`, :128); este
  se arma en una constante de `sources/` y no se cambia el de GitHub.
- **Ritmo:** en serie, un pedido a la vez, como hoy. 500 feeds + unas 200 versiones por día, unos 2,5 minutos.

### Datos

| Dónde | Qué |
|---|---|
| `data/raw/pypi/releases/year=<año de captura>/<run>.parquet` (`_Snapshot` nuevo) | clave `project`, `version` (string); valores `uploaded_at` (timestamp UTC, del feed) y `status` (`available`, `yanked`, `removed`, o **nulo** si nunca se consultó). Procedencia: `source="pypi"`, `acquisition`, `captured_at`, `ingestion_run_id` |
| `data/runs/releases/<id>.json` | Estado (`ok`, `partial`, `failed`), librerías consultadas, fallidas y `skipped` (nombre y código, sin texto de la respuesta), consultas de estado fallidas (`status_failed`), versiones nuevas, retiradas y borradas detectadas, versiones inválidas, pedidos hechos y duración |

- **Por qué `_Snapshot`:** las filas tienen varios valores tipados, nulos y una clave de dos textos; `_Dataset` compara
  un solo entero (store.py:68-73). `_append_snapshot` ya escribe solo lo que cambió (store.py:388-402) y acepta lotes
  parciales: las claves que no vienen en el lote quedan como estaban. Se parte por año de captura, como PEPs y ciclos.
- **Qué entra en cada lote** (lo arma `ingest_releases`, no el store): las versiones que el store no conoce, y las de la
  ventana cuyo `status` cambió. Una corrección se arma con `replace(known, status=...)`: conserva el `uploaded_at`
  guardado, no el `pubDate` de hoy. Una versión conocida que no se volvió a consultar **no** se reenvía; si se
  reenviara con `status` nulo, pisaría el valor guardado como "corrección".
- **`backfill` por proyecto:** la primera captura de **cada librería** (también una que se suma después al catálogo, o
  que falló el primer día) entra como `backfill`; después, `observed`. `Store.package_release_projects()` dice qué
  librerías ya tienen filas, como `backfilled_repos` (store.py:526). Son dos `append` con ids distintos
  (`<id>-releases-backfill` y `<id>-releases`), así no salta `ImmutabilityError` (store.py:389). La primera corrida
  entera son unas 15.000 filas, un par de MB; `status` se consulta solo para las de la ventana y el resto queda nulo.
- **Retroactividad:** sin historial completo. Si una función futura lo necesita, se recupera una vez con la Index API
  (249 MB).
- **Lectura:** `Store.package_releases()` devuelve la fila vigente por (proyecto, versión) y
  `Store.package_releases_runs()` los registros. `site` no toca `store`: `build` arma la vista.
- **Zona horaria:** DuckDB no devuelve columnas `TIMESTAMPTZ` sin `pytz`, que no está en `uv.lock` (verificado: falla
  aun con `SET TimeZone='UTC'`). `_Snapshot` suma, por columna, una expresión de lectura: `uploaded_at` se lee como
  `epoch_us(uploaded_at)` y se arma `datetime` en UTC. Así `known == row` compara igual y `.date()` da el mismo día en
  cualquier máquina. Test con `TZ=America/Argentina/Buenos_Aires`.
- **Tamaño:** unas 200 filas nuevas por día. Con una partición por año de captura y lectura de todas (las de
  `_Snapshot` se leen enteras), son unas 90.000 filas al año: se lee en milisegundos con DuckDB.

### Ingesta: `ingest_releases`

```python
def ingest_releases(source: PyPI, store: Store, projects: Sequence[str], *,
                    now: datetime, deadline: timedelta = timedelta(minutes=6)
                    ) -> PackageReleasesReport
```

1. Los proyectos se recorren empezando en un desplazamiento que rota por día (ordinal del día UTC módulo la
   cantidad), así, si el `deadline` corta seguido, no queda siempre la misma cola sin consultar.
2. Para cada proyecto, `releases_feed`. Un `SourceError` o `MalformedResponse` se anota para ese proyecto y se sigue.
3. Versiones nuevas = las del feed que el store no tiene.
4. **A consultar** = (ítems del feed ∪ filas del store de ese proyecto) con `in_window(uploaded_at, end=today)`. Para
   cada una, `version_status`. Si falla, la versión nueva entra con `status` nulo, la conocida no se toca y suma a
   `status_failed`. Una versión guardada que ya no está en el feed y da 404 queda `removed`.
5. Dos `append`: las filas de proyectos sin filas previas, con `acquisition="backfill"`; el resto, `observed`.
6. **Estado:** `failed` si fallaron todos o si un `append` falló; `partial` si `fallidas * 20 > total` (más del 5 %),
   si `status_failed * 20 > consultadas`, o si se pasó el `deadline` (lo que falta se anota como `skipped`); si no,
   `ok`. Lo escrito queda en los tres casos: son datos válidos.
7. `store.record_package_releases_run(report)` en `data/runs/releases/`. Igual que `runs/reference/`, en su propio
   directorio: `Store.runs()` no lo lee (test: `store.runs() == ()` después de registrar).
8. Una excepción inesperada se registra como `internal_error` y **se relanza**, como en pipeline.py:305-312.

- **En `_ingest` (cli.py:135-143), con despacho explícito:** sin `--only`, ClickPy → referencia → releases;
  `--only reference` corre solo la referencia y `--only releases` solo releases (cambia también el help, cli.py:554).
  Con `--project` (subconjunto de desarrollo) releases no corre, como la referencia. Releases corre en un `finally`:
  si ClickPy o la referencia fallan, o la referencia relanza un error inesperado (pipeline.py:314), releases corre
  igual, y el error se relanza después. El código de salida es el `max` de los tres.
- **Frescura:** `RELEASES_STALE_AFTER = timedelta(days=3)`. Cuentan como buenas las corridas `ok` y `partial` (una
  `partial` trajo datos; si se repite, el `::warning` diario lo muestra). Si la última buena tiene **más de 3 días**,
  `ingest` sale con 1 y lo explica; sin ninguna, se cuenta desde el primer intento (como `stale_sources`). Una corrida
  `partial` o `failed` aislada deja `::warning`. El paso `ingest` ya tiene `continue-on-error` (update.yml:57) y el job
  `report` se pone en rojo.
- **Tiempo:** el paso `ingest` no tiene `timeout-minutes` propio; el job tiene 45 min (update.yml:34), y los lunes
  estrellas (30) + Descubrir (5) dejan poco margen. El `deadline` baja a **6 minutos** (la corrida medida es de unos
  2,5) y el job sube a **55 minutos**. Es el único cambio en `update.yml`. Un test en `tests/test_workflows.py` fija
  que la suma de los `timeout-minutes` de los pasos más el `deadline` y 10 minutos de margen no pasa la del job.

### Clasificación y vista: `releases.py` (puro)

```python
def clean_version(text: str) -> str | None
def kind(version: str, earlier: Iterable[str], *, calver: bool) -> Kind   # "major" | "minor" | "patch" | "date" | "unknown"
def in_window(uploaded_at: datetime, *, end: date, days: int = 7) -> bool
def recent(rows: Iterable[PackageRelease], *, end: date) -> tuple[PackageRelease, ...]
def latest(rows: Iterable[PackageRelease]) -> tuple[PackageRelease | None, PackageRelease | None]   # (estable, pre-release)
```

- **`kind`:** `packaging.version.Version` (ya es dependencia transitiva, 26.3 en `uv.lock`; se declara explícita).
  Versión ilegible → `unknown`. `calver` o primer número ≥ 2000 → `date`. Si no, la estable (ni pre, ni dev, ni
  retirada, ni borrada) más alta
  **menor** que ella entre `earlier`: cambia `major` → mayor; `minor` → menor; si no, parche. Sin anterior →
  `unknown`. Una post-release (`1.2.3.post1`) cuenta como parche.
- **Estable:** ni `is_prerelease` ni `is_devrelease`. Una versión legacy (no PEP 440) no es estable ni pre-release:
  no entra a la lista ni a la ficha.
- **`in_window`:** `end - 6 <= uploaded_at.date() <= end` (fechas UTC). La misma función decide qué se vuelve a
  consultar en la ingesta y qué se muestra.
- **`recent`:** estables, ni retiradas ni borradas (nulo cuenta como disponible), con `in_window(..., end=end)`,
  ordenadas por fecha descendente y después por proyecto. `latest` también excluye retiradas y borradas.
- **Dos fechas:** `window_end` sale de los datos (la fecha de la última corrida buena de releases), así el build es
  reproducible, como `as_of`; `today` es el reloj del build (`_build(args, now().date())`, cli.py:625), como Descubrir, y solo
  sirve para la antigüedad.
- **Vista (`metrics.recent_releases_view(rows, *, catalog, downloads_30d, window_end, today)`)**: `RecentReleases`
  (pydantic, frozen) con `since`, `until`, `age_days`, `stale` (más de 3 días), filas agrupadas por día, el top 5 de
  la portada y, por proyecto, `latest`. La URL de PyPI se arma en la vista con `quote(..., safe='')`, como
  `DiscoverRow.url`; la plantilla no arma URLs. Las descargas de 30 días salen de la misma serie que la ficha.
  Depende de las filas, el catálogo y las descargas; no del store. Con `--project`, `catalog` es `None`
  (cli.py:315): `build` saltea la vista. El sitemap la suma solo (render.py:316).

### Catálogo

- Campo opcional `versioning: calver` en `libraries.yaml`. `Catalog.load` acepta solo ese valor. Lista inicial,
  verificada contra los historiales: las librerías con primer número < 2000 que versionan por año (por ejemplo, pip
  `25.x`, `black`, `attrs`); las de primer número ≥ 2000 (certifi, pytz, tzdata…) ya las cubre la regla. La lista se
  arma en la implementación con un script que marca candidatas (saltos de primer número que coinciden con el año) y
  se revisa a mano.

### Módulos

| Módulo | Cambio |
|---|---|
| `sources/pypi.py` | `releases_feed`, `version_status`, `ProjectNotFound`, lectura con tope por stream, rechazo de `DOCTYPE`, User-Agent |
| `releases.py` (nuevo, puro) | `clean_version`, `kind`, `in_window`, `recent`, `latest` |
| `models.py` | `FeedEntry`, `VersionStatus`, `PackageRelease`, `PackageReleaseBatch`, `PackageReleasesReport`, `RecentReleases`. Los `ReleaseRow`/`ReleasesView` de CPython no cambian |
| `store.py` | `_Snapshot` `releases` con lectura por expresión (`epoch_us`); `package_releases()`, `package_release_projects()`, `record_package_releases_run()`, `package_releases_runs()` |
| `pipeline.py` | `ingest_releases`, `RELEASES_STALE_AFTER`, `stale_releases()` |
| `catalog.py` | `versioning: calver` |
| `metrics.py` | `recent_releases_view(...) -> RecentReleases` (`releases_view` de CPython no cambia) |
| `cli.py` | despacho explícito en `_ingest`, `_ingest_releases` en `finally`, `--only releases`; `build` arma la vista si hay alguna corrida y hay catálogo |
| `.github/workflows/update.yml` | `timeout-minutes` del job: 45 → 55 |
| `site/` | `releases.html`, bloque en `index.html`, línea en `library.html`, `i18n.py`, `methodology.py`; enlaces con la regla del PR #23 |
| `docs/prd.md` | Suma la fuente (RSS y JSON de PyPI) y la atribución |

### Tests (seams)

- **Adaptador** (`httpx.MockTransport`, fixtures recortados de respuestas reales del 2026-12-10, con
  `<author>` reemplazado por `user@example.com` y sin README):
  - feed de 3 ítems → 3 entradas con fecha UTC (`-0000` y `GMT`); el `<author>` del fixture **no** aparece en ningún
    valor devuelto; versión repetida en el feed → una sola entrada;
  - 404 → `ProjectNotFound`; 500 → `SourceError`; XML roto, ítem sin `<title>` o `pubDate` ilegible →
    `MalformedResponse`;
  - `DOCTYPE`, "billion laughs" y entidad externa → `MalformedResponse` en menos de 1 s;
    `pyexpat.version_info >= (2, 4, 1)`;
  - tope por stream: un `MockTransport` con un generador que falla si se lee más allá del tope; feed > 1 MB y JSON
    > 5 MB → `MalformedResponse`;
  - `version_status` con `yanked: true`, `false`, `"true"` (string → `MalformedResponse`) y 404 → `removed`;
  - nombres y versiones con caracteres raros salen con `quote` en la URL; el User-Agent es el esperado.
- **`releases.py`** (unitarios y Hypothesis):
  - mayor, menor, parche, post-release, retroporte (1.2.9 después de 2.0 → parche), CalVer por regla y por catálogo,
    ilegible, sin anterior → `unknown`; una retirada o borrada no sirve como anterior;
  - `in_window` en los bordes: 23:59:59 UTC del día `end - 7` (afuera) y 00:00:00 de `end - 6` (adentro);
  - propiedad: `kind` nunca da `major` si el primer número no cambió; `recent` nunca devuelve pre-releases,
    retiradas ni fechas fuera de la ventana, y no depende del orden de entrada;
  - `clean_version` rechaza `<script>`, espacios, `..`, `.1`, 65 caracteres y U+202E.
- **`ingest_releases`:** primera corrida → `backfill` y consulta solo las de la ventana; segunda sin cambios → no
  escribe; una versión que pasa a retirada → una fila nueva con el `uploaded_at` guardado; **una versión guardada que
  falta en el feed y da 404 → `removed`, y no sale ni en la lista ni en la ficha**; una conocida fuera de la ventana no
  se reenvía; una librería nueva en el catálogo → sus filas como `backfill` aunque el store ya tenga otras; 25 de 500
  fallidas → `ok`, 26 → `partial`; consultas de estado fallidas por encima del 5 % → `partial`; todas → `failed`;
  `deadline` vencido → `partial` con `skipped`, y al día siguiente la rotación empieza en otro proyecto; excepción
  inesperada registrada y relanzada; después de registrar, `store.runs() == ()`.
- **CLI:** sin `--only` corre las tres; `--only reference` no consulta PyPI y `--only releases` no consulta ClickPy ni
  la referencia; releases corre aunque ClickPy falle o la referencia relance (y el error sale después); no corre con
  `--project`; frescura con `now` inyectado: 3 días → 0, 3 días y 1 segundo → 1; `partial` cuenta como buena; sin
  ninguna buena, desde el primer intento.
- **Store:** esquema fijo de `releases` (columnas, orden y tipos) en el test de esquemas de 8a; **ninguna columna con
  `author`, `email`, `maintainer` o `description`**; ida y vuelta de `uploaded_at` con
  `TZ=America/Argentina/Buenos_Aires`: igualdad y `.date()` iguales a los de UTC.
- **Workflow:** el job tiene 55 min y la suma de pasos con tope + `deadline` + 10 min de margen no lo supera.
- **Vista:** `window_end` de los datos y `today` del reloj: con datos de hace 4 días, `stale` es verdadero; el build
  con los mismos datos y otro reloj da la misma lista.
- **Sitio:** snapshots de `/releases/`, la portada y una ficha en EN/ES; una versión con `<b>` (inyectada en la vista,
  saltando `clean_version`) sale escapada; enlaces a PyPI con `target="_blank"` y `rel="noopener noreferrer"`; sin
  corrida no hay bloque ni página; con 3 días de atraso, aviso y bloque oculto. Chrome sin violaciones de CSP en claro y
  oscuro, con control positivo.
- **Mutaciones:** umbral del 5 % (proyectos y consultas de estado), frescura de 3 días, `in_window` compartida, regla
  CalVer, "retirada no es anterior", reenvío de conocidas fuera de la ventana, `backfill` por proyecto, 404 →
  `removed`, tope de bytes, rechazo de `DOCTYPE`, descarte de `<author>`.

### Riesgos de 8c

- **Retirada o borrada fuera de la ventana:** si una versión se retira o se borra después de sus 7 días, la ficha
  puede seguir mostrándola como "Última versión". Pasó 1 vez en 30 días, y dentro de la ventana. Se dice en la
  metodología.
- **El formato del RSS no está versionado:** si PyPI lo cambia, la corrida falla entera (`MalformedResponse` en todas)
  y a los 3 días se pone en rojo. La alternativa (Index API con ETag) queda medida.
- **Tope de 40 ítems:** una librería con más de 40 versiones en 7 días perdería algunas. Hoy el máximo es 15
  (litellm).
- **Clasificación con historial corto:** con 40 versiones, en una librería con muchas pre-releases la estable anterior
  puede no estar guardada; sale "—", no un tipo equivocado.
- **CalVer sin marcar:** una librería con versionado por fecha y primer número < 2000 que no está en la lista sale
  "mayor" una vez por año. Se corrige con una línea en `libraries.yaml`.
- **Carga a PyPI:** unos 700 pedidos por día, en serie, de 2 a 3 minutos, con User-Agent identificable y contenido
  cacheado por su CDN. Está dentro de lo que la documentación pide.
- **Descartadas en la revisión:** un paso propio en `update.yml` para releases (resolvía el tiempo, pero contradice la
  decisión 2 y suma un paso al test del workflow) y guardar una fila completa por consulta y día (más simple de
  razonar, pero unas 200 filas de revisión por día sin cambios reales).

## Etapas candidatas después de la 8

- **Seguridad:** vulnerabilidades por librería del catálogo con OSV (PyPA y GHSA, CC-BY 4.0), con
  atribución por fuente y severidad. Abre su propio diseño (38 MB, licencias mixtas).
- **Impulso de repos:** estrellas ganadas por semana sobre `repo_stars`, cuando haya al menos 4 semanas.

## Recomendación

Empezar por **8a**. Es la de menor riesgo: fuentes sin clave, sin cambios en workflows, y el único texto
externo son títulos de PEPs de 79 caracteres como máximo. Responde directo a "fuente de información", y la
generalización de `store` más el patrón `ingest_reference` quedan listos para 8b y 8c.
