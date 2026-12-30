# ecopy

**The Python ecosystem, year by year.** En el sitio el nombre se escribe **eco-py**: la serpiente del
logo es el guion. El repositorio, el comando y el dominio siguen siendo `ecopy`.

🌐 **[ecopy.pages.dev](https://ecopy.pages.dev)** · sitio estático, bilingüe (EN/ES), actualizado todos
los días.

## Propósito

ecopy busca dar una **mirada global y holística de todo el ecosistema Python**. Los datos existen, pero
están repartidos: las descargas se miran paquete por paquete, las estrellas repo por repo y las versiones
del lenguaje en su propio calendario. Así se ve cada pieza, pero no el conjunto.

ecopy junta esas piezas en un solo lugar y las sigue en el tiempo, desde 2017, para responder preguntas
sobre el ecosistema entero:

- ¿Qué áreas ganan peso: datos e IA, web, infraestructura?
- ¿Qué librerías crecen, cuáles pierden terreno y cuáles acaban de llegar?
- ¿A qué velocidad se adoptan las versiones nuevas de Python?
- ¿Cómo se comparan dos librerías que resuelven lo mismo?

Una métrica sola no alcanza: las descargas están infladas por CI y las estrellas no miden el uso real.
Por eso cada dimensión se muestra por separado, con su fuente y sus sesgos, y **no hay un puntaje
combinado** que las mezcle.

## Qué ofrece

- **Vista anual:** cuota de descargas por categoría, movers, recién llegados, adopción de versiones
  de Python, línea de tiempo del lenguaje y volumen total (con advertencia sobre inflación por CI).
  El año en curso se compara como YTD contra el mismo período del año anterior.
- **Fichas de librerías:** un catálogo de 577 paquetes (unión del top 100 de cada año desde 2017
  + lista curada por categoría) con su serie histórica de descargas. Las más conocidas (141 hoy, al menos dos por categoría) traen
  además una guía: para qué se usan, qué resuelven, por qué convienen y un ejemplo mínimo de código.
- **Comparador** de hasta 4 librerías, enlazable y sin servidor.
- **Versiones de Python:** qué trajo cada una (destacados con su PEP o su "What's New", y todos sus
  PEPs), fase de soporte, último parche y la versión en desarrollo, junto a la línea de tiempo.
- **Metodología:** fuentes, fórmulas, sesgos conocidos y versión metodológica de cada ranking.
- **Estrellas de GitHub** por librería, con su evolución semanal.
- **Descubrir:** repos nuevos de GitHub con Python como lenguaje principal (creados en los últimos 90 días)
  ordenados por estrellas, con la marca "en el catálogo". Lista automática semanal, no una recomendación.
  Como un ranking musical, cada repo muestra si subió (flecha verde), bajó (roja), mantuvo el puesto (amarilla) o
  es nuevo contra la búsqueda anterior; la portada muestra los 5 primeros con sus estrellas.
- **Categorías** en dos niveles (Data & AI, Development, Infrastructure & Operations, Multimedia &
  Specialized, Utilities → subcategorías como ML, desarrollo web o scraping), con página propia, y
  tags para filtrar por característica. En `/library/`, un buscador por nombre se combina con los tags.

Principios: los rankings de años cerrados se congelan, los renombres de paquetes se enlazan pero no se
suman, y cada dato guarda su procedencia.

## Cómo funciona

No hay servidor en runtime y el costo es cero: los datos cambian una vez al día y todo es de lectura, así
que alcanza con un sitio pre-generado. El repositorio es también la base de datos: los Parquet viven en
`data/` y cada actualización es un commit.

### Flujo de datos

Los datos entran por `ingest` (descargas, PEPs y ciclos, y versiones recientes de PyPI), `stars` y `discover`, se validan antes de escribirse y nunca se sobrescriben: una
corrección de la fuente es un archivo nuevo. Las métricas se recalculan en cada build, salvo los años
cerrados, que se leen de lo congelado. Un año recién cerrado que todavía no se congeló se publica como
cierre provisional, así el deploy diario no se corta en enero. Una excepción a propósito: la lista de
Descubrir (`data/discover/latest.json`) se reemplaza entera en cada búsqueda, porque guarda texto de
terceros y un pedido de retiro tiene que poder sacarlo; sus números van append-only en `data/raw/`.

```mermaid
flowchart TD
    accTitle: Flujo de datos de ecopy
    accDescr: Las descargas de ClickPy, el índice de PEPs, los ciclos de endoflife.date y las estrellas de GitHub se validan y se guardan como Parquet en data. La búsqueda de GitHub alimenta la lista de Descubrir, que se reemplaza en cada búsqueda. El RSS y el JSON de PyPI dan las versiones recientes de cada paquete. La API de PyPI da al catálogo la primera versión vigente de cada paquete. Junto con el catálogo alimentan el cálculo de métricas, que genera el sitio estático publicado en Cloudflare Pages.

    clickpy["ClickPy<br/>descargas de PyPI"] --> ingest["ecopy ingest<br/>diario"]
    reference["peps.python.org y endoflife.date<br/>PEPs y ciclos de Python"] --> ingest
    rss["RSS y JSON de PyPI<br/>versiones recientes"] --> ingest
    github["API de GitHub<br/>estrellas"] --> stars["ecopy stars<br/>semanal"]
    search["Búsqueda de GitHub<br/>repos nuevos con Python"] --> discover["ecopy discover<br/>semanal"]
    discover --> raw
    discover --> latest[("data/discover/<br/>lista que se reemplaza")]
    latest --> build
    ingest --> validate{"¿Pasa la<br/>validación?"}
    validate -->|"no: no escribe datos"| runs[("data/runs/<br/>registro de corridas")]
    validate -->|"sí"| raw[("data/raw/<br/>Parquet append-only")]
    stars --> raw
    raw --> metrics["Métricas<br/>DuckDB"]
    catalog[("catalog/<br/>577 paquetes y taxonomía")] --> metrics
    pypi["API JSON de PyPI<br/>primera versión vigente"] -.->|"ecopy catalog starts, a mano"| catalog
    metrics -.->|"ecopy freeze, a mano en enero"| frozen[("data/frozen/<br/>años cerrados")]
    metrics --> build["ecopy build<br/>Jinja2, ECharts y SVG"]
    frozen --> build
    runs -->|"aviso de actualización fallida"| build
    build --> pages["Cloudflare Pages<br/>ecopy.pages.dev"]

    classDef source fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1e3a5f
    classDef store fill:#fef9c3,stroke:#ca8a04,stroke-width:2px,color:#713f12
    classDef output fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d

    class clickpy,github,pypi,reference,rss,search source
    class catalog,raw,runs,frozen,latest store
    class pages output
```

### Actualización diaria

[`update.yml`](.github/workflows/update.yml) corre todos los días a las 05:23 UTC y, los lunes y los jueves a
las 06:53 UTC, suma las estrellas: cada día una mitad de los repos (fija por un hash del nombre), para que cada
corrida quede bajo las 1.000 consultas por hora del `GITHUB_TOKEN`. El paso de Descubrir corre cada día pero busca solo si su lista tiene 7 días
o más; con 10 días sin una búsqueda buena, pone la ejecución en rojo. Si la ingesta falla, el sitio se publica igual con los últimos datos
buenos y un aviso de "Actualización fallida", y la ejecución queda marcada en rojo.

```mermaid
sequenceDiagram
    accTitle: Actualización diaria en GitHub Actions
    accDescr: El cron dispara el job update, que trae datos, los valida, genera el sitio y commitea los datos en main. El job deploy publica el sitio en Cloudflare Pages sin ejecutar código del repositorio.

    participant cron as Cron o manual
    participant update as Job update
    participant fuentes as ClickPy, PEPs, endoflife.date y GitHub
    participant main as Rama main
    participant deploy as Job deploy
    participant cf as Cloudflare Pages

    cron->>update: Dispara, solo desde main
    update->>fuentes: Pide lo nuevo y reobserva 7 días
    fuentes-->>update: Filas y sumas de control

    alt Datos válidos
        update->>update: Escribe Parquet nuevos
    else Datos rechazados o fuente caída
        update->>update: Registra la corrida como failed
    end

    update->>update: ecopy build
    update->>main: Empuja solo el commit de datos
    update->>deploy: Sitio como artefacto
    Note over deploy: Único job con los secretos de Cloudflare
    deploy->>cf: wrangler pages deploy
```

### Módulos

El código está separado por responsabilidad. `cli` coordina, `pipeline` trae y valida, y `site` solo
recibe vistas ya calculadas: **nunca toca el store**. `models` (tipos) y `quality` (discontinuidades de
las fuentes) son compartidos y no se dibujan para no cargar el diagrama.

```mermaid
flowchart TD
    accTitle: Dependencias entre módulos de ecopy
    accDescr: El módulo cli coordina a pipeline, store, catalog, metrics, python_info y site. Pipeline usa sources, store y validate. El módulo site depende de las vistas de metrics y python_info y no accede al store.

    cli["cli<br/>comandos ecopy"]
    pipeline["pipeline<br/>ingesta y corridas"]
    sources["sources<br/>ClickPy, GitHub, PyPI,<br/>PEPs y endoflife.date"]
    validate["validate<br/>reglas de aceptación"]
    store[("store<br/>Parquet y DuckDB")]
    catalog["catalog<br/>paquetes y taxonomía"]
    metrics["metrics<br/>vistas calculadas"]
    python_info["python_info<br/>vista de /python/"]
    site["site<br/>HTML, gráficos, i18n"]

    cli --> pipeline
    cli --> store
    cli --> catalog
    cli --> metrics
    cli --> python_info
    cli --> site
    pipeline --> sources
    pipeline --> validate
    pipeline --> store
    metrics --> catalog
    site --> metrics
    site --> python_info

    classDef entry fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#3b0764
    classDef io fill:#fef9c3,stroke:#ca8a04,stroke-width:2px,color:#713f12
    classDef output fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d

    class cli entry
    class sources,store io
    class site output
```

### Del cambio a producción

Cada etapa se trabaja en su rama y entra a `main` por PR, con `ci.yml` como control. Mergear **no
despliega**: el código nuevo sale en la próxima corrida de `update`, o antes si se la dispara a mano.

```mermaid
flowchart LR
    accTitle: Flujo de trabajo del cambio a producción
    accDescr: Un cambio se desarrolla en una rama con tests, pasa por un pull request con CI y se mergea a main. La siguiente corrida de update, programada o manual, lo publica.

    rama["Rama etapa-N<br/>TDD"] --> hook["pre-commit<br/>ruff y pytest"]
    hook --> pr["Pull request"]
    pr --> ci{"ci.yml<br/>¿en verde?"}
    ci -->|"no"| rama
    ci -->|"sí"| main["Merge a main"]
    main --> update["update.yml<br/>cron o manual"]
    update --> pages["ecopy.pages.dev"]

    classDef control fill:#fef9c3,stroke:#ca8a04,stroke-width:2px,color:#713f12
    classDef output fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d

    class hook,ci control
    class pages output
```

## Tecnologías

| Capa | Tecnología | Para qué |
|---|---|---|
| Lenguaje y entorno | Python 3.12, [uv](https://docs.astral.sh/uv/) | Todo el pipeline y el generador; dependencias fijadas en `uv.lock` |
| Fuentes | [ClickPy](https://clickpy.clickhouse.com/) (ClickHouse), API de GitHub, API JSON de PyPI, índice de PEPs, endoflife.date, [httpx](https://www.python-httpx.org/) | Descargas de PyPI, estrellas, PEPs y ciclos de Python, con reintentos y límites |
| Almacenamiento | [Parquet](https://parquet.apache.org/) con [PyArrow](https://arrow.apache.org/docs/python/), [DuckDB](https://duckdb.org/) | Archivos append-only versionados en Git y consultas sobre ellos |
| Catálogo | YAML, [PyYAML](https://pyyaml.org/) | Paquetes, taxonomía, repos y releases de Python, revisables a mano |
| Sitio | [Jinja2](https://jinja.palletsprojects.com/), CSS y JavaScript propios | HTML pre-generado en EN/ES, tema claro y oscuro, CSP estricta sin inline |
| Código de ejemplo | [Pygments](https://pygments.org/) | Resaltado en el build: tokens con clase y colores en el CSS, sin JavaScript |
| Gráficos | [Apache ECharts](https://echarts.apache.org/) 6, [Pydantic](https://docs.pydantic.dev/), SVG generado en Python | Opciones de gráficos validadas; sparklines sin JavaScript |
| Automatización | [GitHub Actions](https://docs.github.com/actions) | Actualización diaria, estrellas semanales y CI; actions fijadas por SHA |
| Hosting | [Cloudflare Pages](https://pages.cloudflare.com/), Wrangler | CDN sin servidor, con cabeceras de seguridad en `_headers` |
| Calidad | [pytest](https://docs.pytest.org/), [Hypothesis](https://hypothesis.readthedocs.io/), [Ruff](https://docs.astral.sh/ruff/), [pre-commit](https://pre-commit.com/) | Tests de contrato, propiedades y snapshots; lint y formato |

## Roadmap

Detalle y estado en [`docs/ROADMAP.md`](docs/ROADMAP.md). Cada etapa se trabaja en su propia rama.

- **Etapa 0 — Spikes de validación** ✅: cobertura de ClickPy, versiones de Python,
  histórico de estrellas, ECharts vs Plotly, tamaño de los datos.
- **Etapa 1 — Tracer bullet** ✅: un paquete, de ClickPy a una página generada en local.
- **Etapa 2 — Datos completos** ✅: backfill, catálogo y categorías, ingesta y validación.
- **Etapa 3 — Vista anual** ✅: cuotas, movers, versiones de Python y años congelados.
- **Etapa 4 — Base visual, librerías y comparador** ✅: interfaz y navegación, fichas, comparador,
  releases y estrellas. Incluye selector de tema claro y oscuro.
- **Etapa 5 — Publicación del MVP** ✅: EN/ES, metodología, seguridad, accesibilidad y despliegue
  (GitHub Actions + Cloudflare Pages).
- **Etapa 6 — Logo, rankings y datos de las fichas** ✅: marca eco-py, listas de mayor a menor, series
  desde la primera versión vigente en PyPI y porcentajes con 3 decimales.
- **Etapa 7 — Categorías en Libraries y cierre anual** ✅: todas las categorías a la vista en la página
  de librerías, con enlace a sus estadísticas; cuota en "Explore by domain"; cierre provisional del año
  que termina hasta congelarlo a mano en enero.
- **Estáticos con versión** ✅: cada CSS y JS se pide con `?v=` y el hash de su contenido, así una copia
  vieja en caché nunca se cruza con una página nueva.
- **Caída del 2026-08-25 explicada** ✅: PyPI dejó de contar los archivos de metadatos; la metodología lo
  explica y las cuotas que mezclan las dos formas de contar llevan †.
- **Etapa 8a — Novedades de Python** ✅: `/python/` dice qué trajo cada versión, con su fuente; PEPs y
  ciclos de endoflife.date en la ingesta diaria; "Datos hasta" en la portada.
- **Guías de librerías** ✅: sección "Para qué sirve" en las fichas, curada en
  `catalog/library_guides.yaml` (141 librerías, al menos dos por categoría, con el ejemplo resaltado). Se amplía
  por rondas, una guía por categoría, hasta cubrir el 80 % del catálogo.
- **Etapa 8b — Descubrir** ✅: `/discover/` y bloque en la portada con los repos nuevos de Python que ganan
  estrellas.
- **Links externos en pestaña nueva** ✅: todo link que sale del sitio abre en otra pestaña, con aviso para
  lectores de pantalla; la navegación interna sigue en la misma.
- **Guías, ronda 3** ✅: 40 guías más, la siguiente de cada categoría por descargas de 2026.
- **Etapa 8c — Releases recientes** ✅ (PR #25, 2026-12-10): `/releases/` con las versiones estables de los últimos 7 días de las 500
  librerías, bloque en la portada y "Última versión" en cada ficha (RSS y JSON de PyPI, a diario dentro de `ingest`).
- **Guías, ronda 4** ✅: 40 guías más (181 en total): la siguiente de cada categoría por descargas de 2026; imaging ya
  estaba completa y la 40 es typing-extensions. Suma un buscador por nombre en `/library/` y una descripción propia
  en cada página de sección (feedback externo).
- **Guías, ronda 5 + Descubrir semanal + movimiento** ✅: 40 guías más (221 en total), una por cada una de las 36
  categorías con librerías libres más 4 vacantes con las siguientes de todo el catálogo (charset-normalizer, cffi,
  six, pycparser). Descubrir marca el movimiento de cada repo contra la búsqueda anterior, la portada muestra sus
  estrellas en una tabla, y el sitio suma animaciones solo en CSS (variante B: los datos se dibujan al llegar,
  transición entre páginas), siempre respetando "reducir movimiento".
- **Guías, ronda 6** ✅: 40 guías más (261 en total), una por cada una de las 24 categorías que seguían por debajo
  de 10 guías más 16 vacantes con las siguientes de todo el catálogo, todas de soporte (h11, annotated-types,
  typing-inspection, fsspec, httpcore, platformdirs, filelock, pathspec, jmespath, rpds-py, markdown-it-py, yarl,
  multidict, tzdata, referencing, propcache).
- **Guías, ronda 7** ✅: 40 guías más (301 en total), una por cada una de las 18 categorías que seguían por debajo
  de 10 guías más 22 vacantes con las siguientes de todo el catálogo, todas de soporte (de pyasn1 a more-itertools).
- **Buscador de librerías y catálogo de 577** ✅: buscador con sugerencias arriba de `/library/`, 77 librerías nuevas
  tras auditar ClickPy (presidio y scrubadub incluidas) y estrellas en dos corridas por semana.
- **Guías, ronda 8** ✅: 40 guías más (341 en total), una por cada una de las 20 categorías que seguían por debajo
  de 10 guías (siete gracias a las librerías nuevas, como anthropic, datasets o playwright) más 20 vacantes con las
  siguientes de todo el catálogo, sin pasar de 10 por categoría salvo foundations.
- **Guías, ronda 9** ✅: 40 guías más (381 en total), una por cada una de las 11 categorías que seguían por debajo
  de 10 guías más 29 vacantes. Con esta ronda, toda categoría llega a 10 guías o tiene guía en todas sus librerías.
  Nueve vacantes son backports de Python 2 (argparse, enum34, typing…): sus guías dicen que ya no hacen falta.
- **Siguiente:** guías hacia el 80 % del catálogo (462 de 577), con el criterio a definir para pasar de 10 por categoría.
- **Después del MVP:** Trending y Seguridad; cuentas y encuestas.

## Fuentes de datos

- Descargas de PyPI (linehaul), consultadas vía [ClickPy](https://clickpy.clickhouse.com/).
- Estrellas de GitHub: solo conteos, nunca identidades de usuarios.
- Descubrir: [búsqueda de repos de GitHub](https://docs.github.com/en/rest/search/search#search-repositories),
  una vez por semana. Se guarda solo lo del repo (ID, nombre, descripción, fecha, licencia, temas y estrellas),
  nunca datos del dueño más allá del `dueño/repo`. Pedidos de retiro: issue con la plantilla "Pedido de retiro"; el
  `repo_id` va a `catalog/repos_excluded.yaml` y `uv run ecopy discover --prune` lo saca de la lista sin red.
- Releases de Python: lista revisada en `catalog/python_releases.yaml`, que manda; [endoflife.date](https://endoflife.date/python)
  suma el último parche y el fin de correcciones, y avisa si no coincide.
- PEPs: índice de [peps.python.org](https://peps.python.org/) (dominio público o CC0): número, título,
  estado y versiones, nunca autores. Los destacados de cada versión (`catalog/python_highlights.yaml`)
  los redacta eco-py y enlazan a su PEP o a su "What's New".
- Releases recientes de las librerías: el [RSS por proyecto de PyPI](https://docs.pypi.org/api/feeds/) y, para
  las versiones de los últimos 7 días, su JSON (si se retiró o se borró). Se guarda solo versión, fecha y estado,
  nunca el autor ni su email (que el feed trae). `catalog/libraries.yaml` marca con `versioning: calver` las que
  numeran por año.
- El dataset público de PyPI en BigQuery queda como respaldo posible; hoy no se usa.

## Desarrollo

Requiere [uv](https://docs.astral.sh/uv/) y Python ≥ 3.12.

```bash
uv sync                 # entorno + dependencias de desarrollo
uv run pre-commit install   # una vez: ruff + pytest antes de cada commit
uv run pytest           # tests
uv run ruff check . && uv run ruff format --check src tests
```

Para generar una ficha en local, con datos reales de ClickPy:

```bash
uv run ecopy ingest --project fastapi   # primera vez: histórico; después: solo lo nuevo
uv run ecopy build --project fastapi    # genera build/site/
uv run ecopy serve                      # http://127.0.0.1:8000/en/library/fastapi/ con la CSP real
```

Para generar el sitio completo, con el catálogo entero y las páginas por año:

```bash
uv run ecopy ingest   # primera vez: histórico; después: hasta ayer (UTC)
uv run ecopy freeze   # congela los años cerrados que falten; lo ya congelado no se reescribe
uv run ecopy stars    # historia de estrellas; pide GITHUB_TOKEN y se reanuda sola
uv run ecopy discover # lista de Descubrir; pide GITHUB_TOKEN, busca si tiene 7 días o más (--force: igual)
uv run ecopy build    # genera build/site/; un año cerrado sin congelar sale como cierre provisional
uv run ecopy serve    # http://127.0.0.1:8000/en/ con la CSP real, sin caché del navegador
```

**Cierre anual (a mano, desde el 8 de enero).** El 1 de enero el año que terminó pasa a cerrado; hasta
congelarlo, `build` lo publica como cierre provisional y `update.yml` deja una anotación en cada corrida.
Conviene esperar a que pase la ventana de 7 días de reobservación:

```bash
uv run ecopy catalog refresh   # vuelve a pedir el top 100 de los años sin congelar
git diff catalog/top100.yaml   # revisar lo que entra; categorizar en libraries.yaml lo nuevo
uv run ecopy catalog starts    # solo si se agregaron librerías; revisar catalog/series_start.yaml
uv run ecopy freeze            # congela el año; lo ya congelado no se reescribe
```

La historia completa de estrellas ya está en `data/`. Partirla desde cero lleva unas 10.000 consultas
a GitHub, en tandas de `--budget 4000` de 1 h 30 cada una.

## Documentación

- [`docs/prd.md`](docs/prd.md) — requisitos del producto, historias de usuario y decisiones.
- [`docs/ROADMAP.md`](docs/ROADMAP.md) — etapas y estado.
- [`docs/spikes/`](docs/spikes/) — informes y scripts reproducibles de la Etapa 0.
- [`docs/HANDOFF.md`](docs/HANDOFF.md) — estado actual, decisiones clave y próximos pasos.

## Licencia

[MIT](LICENSE). Los datos mostrados pertenecen a sus fuentes (PyPI/linehaul, ClickPy, GitHub) y se
publican con atribución. El sitio incluye [Apache ECharts](https://echarts.apache.org/)
(Apache-2.0; licencia y aviso en `src/ecopy/site/static/vendor/`).
