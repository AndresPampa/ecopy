# Diseño — Etapa 8: eco-py como fuente de información e insights

> Fecha: 2026-11-27 · Estado: **aprobado por el usuario (2026-11-30); revisado por `design-reviewer` (REVISE → cambios incorporados);
> 8a en curso** · Ramas `etapa-8a-python`,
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

## 8b — Descubrir repos (diseño de alto nivel; se detalla al empezar 8b)

- **Fuente:** `GET /search/repositories?q=language:Python created:>=<hoy−90d> stars:>=50 fork:false
  archived:false&sort=stars&order=desc`, 10 páginas de 100 (10 consultas, con un límite de 30/min). Con el
  orden por estrellas, el piso de 50 solo acota candidatos; lo que se muestra es el top 50.
- **Cadencia:** semanal, los **jueves**, con un cron propio en `update.yml` y un paso `ecopy discover` con
  `GITHUB_TOKEN` solo en ese paso. No suma minutos al lunes de `stars`. Acciones fijadas por SHA y sin
  permisos nuevos (el job ya tiene `contents: write`).
- **Datos:** `repo_meta` (clave `repo_id`; valores `full_name`, descripción truncada a 200 caracteres,
  `created_at`, licencia SPDX y topics validados `[a-z0-9-]{1,50}`), escrito solo si cambia, y `repo_stars`
  (clave `repo_id`, `week`; valor `stars`) para medir impulso más adelante. Ningún dato del dueño: ni
  avatar, ni tipo, ni nombre, ni perfil.
- **Lista de exclusión:** `catalog/repos_excluded.yaml` por `repo_id` (sobrevive renombres), con
  `full_name` como comentario legible.
- **Lo que se muestra** sale solo de la última búsqueda. Un repo borrado o privado desaparece del sitio a la
  semana siguiente.
- **Excepción documentada:** el PRD hoy excluye "cualquier dato de identidad de usuarios de GitHub"
  (prd.md:225), pero `repos.yaml` ya guarda nombres como `Delgan/loguru` o `giampaolo/psutil`. La enmienda
  distingue dos cosas:
  - **El espacio de nombres del dueño dentro del nombre de un repo:** se permite. Cubre `repos.yaml`,
    `star_weeks`, `repo_meta` y los comentarios de `repos_excluded.yaml`.
  - **Identidades de personas** (stargazers, contribuidores, perfiles, avatares): siguen prohibidas.
- **Riesgo de contenido:** promover en la portada repos arbitrarios expone a malware, typosquatting y
  estrellas compradas, y la lista de exclusión solo actúa después. 8b suma una mitigación previa, como una
  antigüedad mínima o un piso de forks, y una nota de "no es una recomendación".
- **Lo que se muestra** sale de las filas de `repo_stars` de la última semana, no de `repo_meta`, que es
  append-only y conserva repos viejos.

**Abiertos para el diseño de 8b:**
- `data/` está versionado: un `full_name` y una descripción quedan en la historia de git aunque el repo se
  borre. Opciones: aceptarlo como riesgo, o no guardar la descripción en `raw` y mostrar solo nombre y
  números.
- Leer la política de uso aceptable de GitHub.
- Templates (`is_template`) y mirrors (`mirror_url`) se filtran en código: confirmar que la búsqueda trae
  esos campos.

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
