# Diseño — Etapa 8: eco-py como fuente de información e insights

> Fecha: 2026-11-27 · Estado: **aprobado por el usuario (2026-11-30); revisado por `design-reviewer` (REVISE → cambios incorporados);
> 8a mergeada (PR #16); 8b detallado el 2026-12-02, revisado por `design-reviewer` (REVISE → cambios incorporados), aprobado por el usuario el mismo día e implementado el 2026-12-03 en `etapa-8b-descubrir`** · Ramas `etapa-8a-python`,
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

## 8c — Releases recientes del catálogo (alto nivel)

- Versiones publicadas en los últimos 7 días de las 500 librerías, con el tipo de cambio
  (mayor/menor/parche, por PEP 440). Bloque en la portada y, quizá, en cada ficha.
- **Fuente candidata:** la API JSON de PyPI (ya en `sources/pypi.py`), unas 500 consultas en 1–2 min.
  **Abierto:** cadencia diaria o semanal; si `X-PyPI-Last-Serial`/ETag permite pedir solo lo que cambió;
  leer los términos de servicio vigentes de PyPI.

## Etapas candidatas después de la 8

- **Seguridad:** vulnerabilidades por librería del catálogo con OSV (PyPA y GHSA, CC-BY 4.0), con
  atribución por fuente y severidad. Abre su propio diseño (38 MB, licencias mixtas).
- **Impulso de repos:** estrellas ganadas por semana sobre `repo_stars`, cuando haya al menos 4 semanas.

## Recomendación

Empezar por **8a**. Es la de menor riesgo: fuentes sin clave, sin cambios en workflows, y el único texto
externo son títulos de PEPs de 79 caracteres como máximo. Responde directo a "fuente de información", y la
generalización de `store` más el patrón `ingest_reference` quedan listos para 8b y 8c.
