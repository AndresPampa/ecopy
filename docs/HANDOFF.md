# HANDOFF — ecopy (métricas históricas del ecosistema Python)
> Leer esto primero antes de tocar nada.
> Last updated: 2026-12-29 · branch: `guias-ronda-9` (desde `9af724c`, sin commit); PR #31, #32 y #33 mergeados.
> El bot suma commits `data:` a diario: `git pull` antes de trabajar · sitio: https://ecopy.pages.dev · remoto
> `origin` = https://github.com/AndresPampa/ecopy.git

## Current State
- **Ronda 9 en `guias-ronda-9`, sin commit** (2026-12-29): 381 guías (`NINTH_ROUND`: las 11 categorías con
  pendientes por debajo de 10 más 29 vacantes, con el tope de 10 por categoría salvo foundations). Cierra la primera
  fase: toda categoría tiene 10 guías o ya no le quedan librerías sin guía (lo vigila el test). Commit y PR:
  `build/guias-ronda-9-commit.txt` y `-pr.md`. Ronda 8 (PR #32) y tooltip del comparador (PR #33) mergeados.
- **Buscador de librerías + auditoría del catálogo, mergeado** (PR #31, `a40878c`, 2026-12-23; sale con la corrida diaria):
  combobox arriba de `/library/` (EN/ES) que sugiere hasta 8 librerías al escribir y abre la ficha al elegir
  (`static/finder.js`, `catalog.html`, `site.css`, claves `finder_*` en `i18n.py`). Auditoría con ClickPy
  (`build/auditoria-catalogo.md`, fuera de git): 183 candidatas; entran 77 elegidas por el usuario como "núcleo
  curado" → 577 librerías, 533 repos. Historia de descargas bajada (`ingest --project`), `series_start.yaml` con 5
  inicios nuevos, `data/frozen/` regenerado (copia del anterior en el scratchpad; también está en git). Estrellas en
  dos mitades (`ecopy stars --part 1|2`, lunes y jueves; primero se actualizan los repos con historia y después
  se bajan las historias nuevas). 943 tests, ruff limpio, 8 de 8 mutaciones en rojo, Chrome sin problemas en 8
  combinaciones con CSP real. Commit y PR: `build/buscador-y-catalogo-commit.txt` y `-pr.md`.
- **Ronda 7 en producción** (PR #30, verificado el 2026-12-23): 301 guías (`SEVENTH_ROUND`: las 18 categorías por
  debajo de 10 guías más 22 vacantes de foundations, las siguientes de todo el catálogo).
- **Ronda 6 en producción** (PR #29, verificado el 2026-12-23): 261 guías (`SIXTH_ROUND`: las 24 categorías por
  debajo de 10 guías más 16 vacantes de foundations, las siguientes de todo el catálogo, elegidas por el usuario).
  Incluye la verificación en producción del PR #28 en este handoff.
- **Ronda 5 + Descubrir semanal + animaciones, en producción** (PR #28, verificado el 2026-12-21): 221 guías (`FIFTH_ROUND`: 36 categorías más
  charset-normalizer, cffi, six y pycparser, elegidas por el usuario siguiendo el precedente de la ronda 4).
  Descubrir sigue ordenado por estrellas y buscando cada 7 días; ahora cada repo muestra su movimiento contra la
  búsqueda anterior (`discover_view(history=store.discover_stars())`: flecha SVG verde/roja/amarilla o "nuevo",
  `previous_on`, metodología EN/ES) y la portada muestra los 5 primeros en una tabla con "Estrellas". Animaciones
  solo en CSS, variante B elegida por el usuario entre tres vistas previas (`build/preview-animaciones/{a,b,c}`):
  DESIGN.md, sección "Movimiento". 930 tests, ruff limpio, 17 de 17 mutaciones en rojo con el árbol restaurado,
  Chrome sin violaciones de CSP en 24 combinaciones (control positivo con 2) y 0 animaciones con movimiento reducido.
- **Producción verificada el 2026-12-12** (corrida `update` del 2026-12-11 22:08 UTC, commit `cc9adf5`): 8c publicada.
  `data/runs/releases/20261211T220843Z.json` con `ok` (500 proyectos, 695 pedidos, sin fallas), 17.859 filas
  `backfill` en `data/raw/pypi/releases/`, `/es/releases/` con la ventana de 7 días, "Releases recientes" en la
  portada y "Última versión: 26.3.1 · 10 dic 2026" en `/es/library/pip/`. Búsqueda semanal de Descubrir ok
  (`data/runs/discover/20261211T220854Z.json`: 200 candidatos, 50 elegidos). El buscador de `/library/` y la
  descripción nueva de `/python/` ya se ven en producción.
- **Ronda 4 de guías + buscador y descripciones mergeados** (PR #27, `9cdd80c`, 2026-12-12): 181 guías,
  `FOURTH_ROUND` y `ORIGINAL_GUIDES`; descripción propia por página de sección; buscador por nombre en `/library/`;
  arreglo de `tests/test_workflows.py` (ver Failed Approaches). 913 tests.
- **Producción verificada el 2026-12-11 00:06 UTC** (corrida `f54c289` del 2026-12-10): links externos del PR #23
  (`target="_blank"` en `/es/library/requests/`) y ronda 3 del PR #24 (`/es/library/urllib3/` con "Para qué sirve")
  publicados. `/es/releases/` todavía da 404: 8c se mergeó después de esa corrida.
- **Links externos en pestaña nueva mergeados** (PR #23, `c50f2dd`, 2026-12-09).
- **Etapa 8c mergeada** (PR #25, `d09dc66`, 2026-12-10; diseño aprobado por el usuario el mismo día): sección 8c de
  `docs/design/etapa-8-fuente-de-informacion.md` (decisiones, revisión de `design-reviewer` y "Implementación").
  `sources/pypi.py` (`releases_feed`, `version_status`, `ProjectNotFound`, tope por stream, rechazo de `DOCTYPE`,
  User-Agent), `releases.py` (puro: `clean_version`, `kind`, `in_window`, `recent`, `latest`), `_Snapshot` `releases`
  con lectura `epoch_us` en `store.py`, `pipeline.ingest_releases` + `stale_releases`, `--only releases` y despacho
  explícito en `cli._ingest` (releases en un `finally`), `metrics.recent_releases_view`, `/releases/`, bloque en la
  portada y "Última versión" en la ficha, metodología EN/ES, PRD, `versioning: calver` en 14 librerías y
  `update.yml` con el job a 55 min. 908 tests, ruff limpio, 26 de 26 mutaciones en rojo con el árbol restaurado,
  Chrome sin violaciones de CSP (16 combinaciones + control positivo con 2). Corrida real sobre una copia de `data/`:
  500 librerías, 717 pedidos, 46 s, 17.859 versiones, 188 KB. **`data/` real no tiene corrida de releases**: la
  primera la hace la corrida diaria después del merge (o `uv run ecopy ingest --only releases` a mano).
- **Ronda 3 de guías mergeada** (PR #24, `7913073`, 2026-12-10): 40 guías nuevas en `catalog/library_guides.yaml` (141 en
  total, al menos dos por categoría) y `THIRD_ROUND` en `tests/test_catalog.py` (40, todas con guía, una por categoría,
  ninguna de `FIRST_BATCH`/`SECOND_ROUND`). Ranking recalculado: igual al del 2026-12-09. 40 de 40 ejemplos corridos
  aislados (detalle en `build/guias-ronda-3-pr.md`), 40 enlaces con 200, 761 tests, CSP limpia en Chrome. Producción
  todavía sin los links externos el 2026-12-09 21:57 UTC (0 `target="_blank"` en `/es/library/requests/`).
- **Etapa 8b en producción** (PR #21, `aba60af`, 2026-12-04): `/discover/` EN/ES con los 50 repos nuevos de Python
  que ganan estrellas y bloque de 5 en la portada. Primera búsqueda real con `discover` a mano: corrida
  `data/runs/discover/20261204T022653Z.json` ok (2 consultas, 200 candidatos, 3 muy nuevos, 4 por tope de dueño, 50
  elegidos); `data/discover/latest.json` en `main` desde `f393eb4`. Módulos y cambios respecto del diseño: sección 8b de
  `docs/design/etapa-8-fuente-de-informacion.md`. Pedidos de retiro con la plantilla `.github/ISSUE_TEMPLATE/retiro.yml`
  (visible en Issues → New issue); la etiqueta `retiro` existe desde el 2026-12-04 y la plantilla la aplica.
- **Guías, ronda 2 mergeada** (PR #19, `094da6d`, 2026-12-03): 101 guías, al menos una por categoría. En producción con
  la corrida siguiente al merge.
- **Guías, tanda 1 + resaltado mergeados** (PR #18, `63923e6`, 2026-12-02): 30 guías de uso directo y resaltado en el
  build (`site/code.py`, variante C).
- **Guías de librerías mergeadas** (PR #17, `db73b63`, 2026-12-01): 31 guías y la sección "Para qué sirve".
- **Producción verificada** (2026-12-03): la corrida del 2026-12-03 05:18 UTC publicó 8a y las guías hasta el PR #18:
  `/en/python/` con fases y destacados, "Para qué sirve" con resaltado en `/es/library/requests/`, y
  `data/runs/reference/20261203T051833Z.json` con `ok` en `peps` y `endoflife`. Las guías de la ronda 2 (p. ej.
  `/es/library/pygame/`) salen con la próxima corrida.
- **Etapa 8a mergeada** (PR #16, `974fd39`, 2026-12-01). Diseño aprobado: `docs/design/etapa-8-fuente-de-informacion.md`
  (alcance con `grill-me`, revisado por `design-reviewer`; los cambios durante la implementación están al
  principio del documento). `/python/` muestra, por versión, destacados curados con su fuente
  (`catalog/python_highlights.yaml`, 23 para 3.10–3.15; cada PEP citado se verifica contra el índice real), los
  PEPs de la versión plegados, fase (bugfix, solo seguridad, sin soporte), último parche y la versión en desarrollo
  (3.16). Variante visual A, elegida por el usuario. La portada dice "Datos hasta <as_of>".
  `ecopy ingest` captura PEPs (peps.python.org) y ciclos (endoflife.date) después de ClickPy, aunque ClickPy
  falle; cada fuente por su lado, en `_Snapshot` (store), con registro en `data/runs/reference/`. Si una fuente
  pasa más de 7 días sin una captura buena, `ingest` sale con 1 (el job `report` se pone en rojo; `update.yml`
  no cambia). `ingest --only reference` corre solo eso. Primera captura real incluida (749 PEPs, 23 ciclos,
  22 KB). 571 tests, 31 de 31 mutaciones detectadas con el árbol restaurado, Chrome sin violaciones de CSP
  (20 combinaciones: portada, `/python/` y metodología en EN/ES, claro/oscuro, 1280/390 px; control positivo con 2
  violaciones).
- **PR #15 en producción** (verificado el 2026-11-30): † en `/es/year/2026/` y en la portada, metodología con el
  enlace al blog de PyPI.
- **Caída del 2026-08-25 explicada, mergeada** (PR #15, `9514c64`, 2026-11-26; sale con la corrida siguiente). Desde el
  2026-08-24 PyPI deja de contar los `.metadata` (PEP 658) y otros archivos que no son distribuciones
  ([blog de PyPI](https://blog.pypi.org/posts/2026-08-31-download-counts/)); no es retroactivo y el 24 ya mezcla
  las dos cuentas. La baja no es pareja entre paquetes, así que además del volumen afecta las cuotas.
  (1) `quality.py`: la discontinuidad pasa al 24 (`PYPI_COUNTS_ONLY_DISTRIBUTIONS`) y se suma `SHARE_BREAKS`
  (solo ese cambio; el salto de 2018 fue parejo). (2) `YearView.share_breaks` (cortes dentro del año) y
  `mover_breaks` (cortes entre el año anterior y este). (3) Metodología EN/ES con la causa y el enlace al blog.
  (4) Aviso "variante C", elegida por el usuario entre tres vistas previas: nota con † bajo "Share by domain and
  category" y † en las columnas "Share" y "Change (share points)"; en 2027 solo movers lleva † y su nota dice que se
  compara con 2026; en la portada, la columna "2026†" y la misma nota bajo el gráfico. 465 tests, 11 de 11
  mutaciones detectadas, build real revisado en claro y oscuro. Sin estilos ni scripts nuevos (la CSP no cambia).
- **Producción verificada** (2026-11-26): `site.css?v=7d59dbae1420` igual al de `main`, `max-age=0,
  must-revalidate`, datos al 2026-11-25. Las corridas diarias entran entre las 13:27 y las 16:00 UTC. Las dos
  corridas de estrellas (lunes 16 y 23) terminaron bien: paso `stars` de 18,4 min contra `--max-minutes 25`, con
  `star_weeks/*-observed.parquet` en `main`.
- **PR #14 publicado** (2026-11-15). Producción (https://ecopy.pages.dev) ya muestra las Etapas 6 y 7: título
  "· eco-py", serpiente en la cabecera, categorías en `/en/library/`. El PR #14 sale con la próxima corrida de
  `update.yml`. Las corridas programadas funcionan: commits `data:` del 13, 14 y 15 de noviembre, entre las
  12:19 y las 13:15 UTC (el cron de las 05:23 UTC entra unas 7 horas tarde). Un merge sale recién con esa
  corrida; para adelantarlo, Actions → update → Run workflow sobre `main`.
- **Estáticos con versión mergeados** (PR #14, `b87891a`, 2026-11-15). Con `ecopy serve` el usuario vio
  el logo alternando entre el viejo y el nuevo, y el nuevo apilado (eco / serpiente / py): HTML nuevo con un
  `site.css` viejo que el navegador reusaba por heurística (el servidor local no mandaba `Cache-Control`).
  Arreglo: el global de Jinja `asset()` (`render.py`) arma `/static/<archivo>?v=<12 hex del SHA-256>` en todas
  las plantillas, y `serve` manda `Cache-Control: no-cache`. Las instantáneas quitan el `?v=` para no romperse
  con cada cambio de CSS. 453 tests, 5 de 5 mutaciones detectadas, Chrome por CDP: 52 combinaciones sin
  violaciones, logo de 30 px en todas. Producción manda `max-age=0, must-revalidate` y no debería verlo.
- **Etapa 7 mergeada** (PR #13, `6616751`, 2026-11-12). (1) "Explore by
  domain" muestra la cuota al lado de cada dominio. (2) `/library/` tiene, arriba de la tabla, un bloque por
  dominio con todas sus categorías (cantidad y cuota, opción A) y, plegado, el ranking de las 40 con barras
  (opción B); el usuario pidió la mezcla. (3) Cierre anual: un año cerrado sin congelar se publica como
  **cierre provisional** (nota en la página del año y en la metodología, aviso en stderr y `::warning` en
  Actions); `catalog refresh` vuelve a pedir los años sin congelar y saltea un año sin datos. 450 tests, 25 de
  25 mutaciones detectadas, Chrome por CDP sin violaciones (52 combinaciones, con control positivo). Simulado
  con datos reales sin el congelado de 2025: `build` sale con 0 y la vista provisional es idéntica a la
  congelada. `update.yml` no cambió.
- **Etapa 6 mergeada** (PR #12, `b256cc2`, 2026-11-12): marca **eco-py** con la serpiente como guion (inline en
  `_base.html`, favicon nuevo) y nombre visible cambiado en todo el sitio; repo, comando, paquete y dominio
  siguen siendo `ecopy`. Dominios, categorías dentro de cada dominio e índice del comparador van de mayor a
  menor; movers no cambia. 35 librerías empiezan en su primera versión vigente en PyPI
  (`catalog/series_start.yaml`). Porcentajes, crecimiento y puntos de cuota con 3 decimales. 434 tests.
  En producción desde la corrida del 2026-11-13.
- **MVP publicado (Etapa 5 cerrada, 2026-11-10):** https://ecopy.pages.dev, desplegado por `update.yml`
  (PR #9). Verificado contra producción: `/` → `/en/` (302), CSP y cabeceras de `_headers`, 404 reales y
  Chrome sin violaciones de CSP (12 páginas × claro/oscuro × 1280/390 px, con control positivo). 405
  tests. Auditoría: `~/security-audit-skill/ecopy/run-1/REPORT.md`. El cron diario ya corre
  (confirmado del 13 al 15 de noviembre); el paso `stars` todavía no corrió en Actions.
- **Ajustes visuales de la Etapa 4 mergeados** (PR #8): selector de tema (Pythonista =
  oscuro, Pythoneer = claro), créditos en el pie, cabecera alineada con el contenido y comparador
  vacío sin eje suelto. 345 tests, 5 mutaciones detectadas, Chrome sin violaciones de CSP (con control
  positivo) en los dos temas, a 1280 y 390 px.
- **Etapa 0 (spikes) mergeada** (PR #2): S1–S5 confirmados, informes en `docs/spikes/`.
- **Etapa 1 (tracer bullet, LOCAL) mergeada** (PR #3): los 6 slices están hechos, 73 tests en verde.
  `ecopy ingest → build → serve` funciona de punta a punta con datos reales de `fastapi` (2.891
  días, `data/` = 120 KB): página EN/ES con tabla anual, tabla mensual y gráfico ECharts,
  servida con la CSP real. Sin violaciones en Chrome headless (con control positivo), tooltip y
  móvil verificados. Diseño: `docs/design/etapa-1-tracer-bullet.md`.
- **Etapa 3 (vista anual, LOCAL) mergeada** (PR #5): 252 tests y 54 mutaciones con arnés
  corregido, sin violaciones de CSP en Chrome. `ecopy freeze` ya corrió en `data/` (2017–2025,
  metodología 1, sin commit) y `ecopy build` completo funciona: 500 fichas y 10 años en 9 s.
- **Etapa 4 mergeada** (PR #6 y #7): base visual (dirección Estratos), fichas ampliadas,
  catálogo con sparklines y filtro por tags, dominios y categorías, comparador, releases y `ecopy
  stars`. 340 tests, 41 mutaciones detectadas, Chrome sin violaciones de CSP (con control positivo).
  Build real: 500 fichas y 10 años, con estrellas. **Corrida real de estrellas completa** (2026-11-10):
  458 de 458 repos, 0 fallidos, 264.876 semanas; suma semanal contra total de GitHub con diferencia
  máxima de 3 estrellas. Las filas repetidas por clave son revisiones: gana la última. Los 9 nombres
  movidos ya están corregidos en `repos.yaml`; sus filas viejas quedan en `data/raw/github` sin usarse.
- **Etapa 2 (datos completos, LOCAL) mergeada** (PR #4). Corrida
  real: 500 paquetes desde 2016-01-22 (1.708.804 filas), totales de PyPI (3.866 días), versiones de
  Python (2.322 filas), `data/` = 7,4 MB, 42 s; reobservación sin archivos nuevos; 1.000 páginas en
  9 s. Diseño: `docs/design/etapa-2-datos-completos.md`. Quedan abiertos los slices 7 y 8.
- **PRD vigente** en `docs/prd.md` con las decisiones de S1–S5 y del diseño de la Etapa 1.
- **GitHub Actions y Cloudflare Pages (S6) quedan para la Etapa 5** (decisión del usuario).
- Tooling del agente local y fuera de git (`.claude/`, `.codex/`, `.agents/`, `skills/`,
  `openspec/`, `scripts/hooks|bash/`, `docs/workflows|guides|prompt_templates/`, `AGENTS*/CLAUDE*`,
  `brainstorming.md`, `categorias.md`, `build/`).

## Next Steps
- **Orden acordado con el usuario (2026-12-04):** 1) ~~links externos~~ (PR #23) → 2) ~~guías, ronda 3~~ (PR #24) → 3) ~~8c~~
  (PR #25) → ~~guías, ronda 4~~ (PR #27) → ~~guías, ronda 5 + Descubrir semanal + animaciones~~ (PR #28) → ~~guías, ronda 6~~ (PR #29) → ~~guías, ronda 7~~ (PR #30) → ~~buscador + catálogo~~ (PR #31) → ~~guías, ronda 8~~ (PR #32) → ~~tooltip del comparador~~ (PR #33) → guías, ronda 9 (sin PR).
- [ ] **Estrellas de las 77 nuevas:** el lunes 28 terminó `complete` (686 consultas, 9 con historia nueva, 0
      pendientes); el jueves 24 cortó por presupuesto (`partial`, 950 consultas, 28 con historia nueva, 6
      pendientes). Revisar que la corrida del jueves 31 cierre `complete` con los 6 pendientes.
- [ ] **Guías, ronda 10 (cuando se pida): definir criterio con el usuario.** Primera fase cumplida con la ronda 9;
      faltan 81 para el 80 % (462 de 577). Ya no hay categorías por debajo de 10 con pendientes, así que el tope
      de 10 por categoría deja de servir: proponer, por ejemplo, las siguientes por descargas de todo el catálogo.
- [ ] **Pedido de retiro, cuando llegue:** `repo_id` + `reason` en `catalog/repos_excluded.yaml`, `ecopy discover
      --prune` (saca el texto del JSON sin red) y commit. No se excluye por contenido (ver Key Decisions).
- [ ] **Próxima búsqueda automática:** el 2026-12-25; revisar que el registro salga ok (la del 2026-12-18 salió ok).
- [ ] **Usuario:** borrar las ramas mergeadas (comandos dados el 2026-12-11): locales `docs-cierre-8b`,
      `etapa-8b-descubrir`, `etapa-8c-releases`, `guias-librerias`, `guias-ronda-2`, `guias-ronda-3`, `guias-tanda-1`,
      `investigar-caida-2026-08-25`, `links-externos`; remotas las mismas más `etapa-8a-python`. Ninguna sin mergear.
- [ ] **Cada octubre (salida de una versión): sumar sus destacados** a `catalog/python_highlights.yaml` (3 a 6, con
      PEP o ancla del What's New verificada) y la versión a `python_releases.yaml`. Hasta entonces el build avisa
      "está en endoflife.date y no en python_releases.yaml".
- [ ] **Octubre de 2027 (salida de 3.16): revisar si endoflife.date pasa a mandar sobre `python_releases.yaml`.**
      Criterios en `docs/design/etapa-8-fuente-de-informacion.md` ("YAML contra endoflife.date"). Hasta entonces,
      el YAML manda.
- [ ] **Usuario, desde el 2027-01-08: cierre de 2026.** `uv run ecopy catalog refresh` → revisar `git diff
      catalog/top100.yaml` (categorizar en `libraries.yaml` lo que entre; si no, `Catalog.load` falla y con él
      `build`) → si hubo librerías nuevas, `uv run ecopy catalog starts` y revisar `series_start.yaml` →
      `uv run ecopy freeze` → commit. Entre el 1 y el congelado el sitio muestra 2026 como cierre provisional.
      2026 se congela con `share_breaks`/`mover_breaks` (van en el JSON): revisar que la página congelada mantenga †.
- [ ] **Revisar las 15 librerías con descargas previas que NO se recortan** (promedio ≥ 100 por día antes de la primera
      versión vigente): `atomicwrites` (285 M: mismo proyecto, versiones borradas y vueltas a subir), `opencv-python`,
      `ortools`, `torch`, `lightning`, `tensorflow`, `flet`, `arcade`, `dvc`, `snowflake-connector-python`, `locust`,
      `darts`, `openai-whisper`, `backtrader`, `pymupdf`. Si alguna es un nombre reusado, hace falta una lista manual
      aparte: el umbral no distingue. `locust` y `backtrader` son los dudosos.
- [ ] **Al agregar librerías al catálogo, correr `uv run ecopy catalog starts`** (unas 500 consultas a la API JSON de
      PyPI, 1 a 2 minutos) y revisar el diff de `catalog/series_start.yaml`. `update.yml` no lo corre.
- [ ] **Decidir si las vistas anuales también descuentan lo anterior al inicio de serie.** Hoy `YearView` y
      `data/frozen/` siguen contando esas descargas (son ínfimas: openai sumó 2.173 en 2018). Cambiarlo obliga a
      regenerar `data/frozen/`.
- [ ] El usuario dijo "en todas lo vi mal" sobre los rankings, pero los listados de librerías ya salían de mayor a
      menor; se ordenaron las tres listas que no lo estaban. Si se refería a otra, falta saber cuál.
- [ ] Vigilar el paso `stars` (18,4 min de 25): si crece el catálogo de repos, subir `--max-minutes` o el presupuesto.
- [ ] Opcional (endurecimiento del informe, sección 6): `wrangler` sin lockfile en el job con secretos;
      verificar que el artefacto no tenga `_worker.js`/`_routes.json`/`functions/`; ~~JSON inválido como `SourceError` en `github.py`~~ (hecho en 8b:
      `MalformedResponse`); `validate._volume` con mediana 0; `.gitignore` para
      `*.pem`/`*.key`; `?tag=` sin `urlencode`.
- [ ] Más adelante: `python_minor` codificado (hex) solo si ClickPy empieza a traer 0x1e/0x1f. Al hacerlo,
      reproducir el escape TSV de ClickHouse (`'` → `\'`, `\\`) o migrar claves: hoy hay 2 valores
      guardados con `\'` que cambiarían de clave y duplicarían la fracción "otros" en `metrics`.
- [ ] Si cambia una categoría de `catalog/libraries.yaml`: borrar `data/frozen/` y volver a correr
      `uv run ecopy freeze`. `repo` y tags no lo invalidan.
- [ ] La portada lista "Mayores subas de 2027" sin † aunque crucen el cambio de PyPI (la nota de la columna 2026†
      sigue visible). Decidir en enero si hace falta marcarla.
- [ ] Opcional: activar hooks de Claude Code copiando `.claude/settings.template.json` →
      `.claude/settings.json` (hoy los guards solo corren en Codex).

### Ideas para la próxima etapa (pedidas por el usuario el 2026-11-26, sin diseño)
Objetivo que planteó el usuario: "la página todavía no funciona como una fuente de información de Python ni como
fuente de insights de nuevos releases y librerías"; quiere darle una vuelta de tuerca.
- [ ] **1. Novedades de cada versión de Python** en `/python/`: qué agrega y mejora cada release, junto a la línea
      de tiempo actual (`catalog/python_releases.yaml`). Ojo con los datos: el usuario dio de ejemplo "3.15 agrega
      el match", pero `match` (PEP 634) llegó en 3.10; cada novedad necesita fuente (PEP o "What's New" de
      docs.python.org). El texto externo se trata como no confiable: autoescape, sin `|safe`, sin Markdown externo.
- [ ] **2. Última actualización visible.** Ya existe en el pie ("Última actualización: <fecha>", de
      `SiteStatus.last_updated`, `_base.html:44`), pero pasa desapercibida. Falta decidir dónde mostrarla sin
      molestar (p. ej. bajo el título de la portada) y si se muestra la fecha de la corrida o el último día con datos
      (hoy difieren en 1 día).
- [ ] **3. Nuevas fuentes de datos** (API, scraping u otras) para enriquecer releases y librerías. Revisar términos
      de uso y licencia de cada sitio; sostener procedencia por fila, atribución y nunca identidades de usuarios.
      Fuentes actuales: ClickPy, API JSON de PyPI, GitHub (`src/ecopy/sources/`).
- [x] **4. Sección de repos de GitHub escritos mayormente en Python** (Etapa 8b, 2026-12-03) para descubrir repos interesantes (lenguaje
      principal Python). Hoy solo se siguen los repos del catálogo (`catalog/repos.yaml`, estrellas semanales). El
      presupuesto del `GITHUB_TOKEN` ya usa 18,4 de 25 min los lunes: una búsqueda nueva tiene que entrar ahí o en
      otro horario.

## Key Decisions & Why
- **Ronda 4 con typing-extensions como guía 40** (usuario, 2026-12-11): imaging ya estaba completa, así que la
  vacante va a la siguiente sin guía de todo el catálogo por descargas de 2026, en vez de quedarse en 39.
- **Links externos en pestaña nueva** (2026-12-04, pedido del usuario): `target="_blank"`, `rel` con `noopener
  noreferrer` (los perfiles conservan `me`; Descubrir, `nofollow ugc`) y `aria-describedby="new-tab"`, que apunta a un
  `<span id="new-tab" hidden>` por página con el aviso en el idioma de la página (técnica WCAG G201, sin cambio visual
  ni CSS). Los internos (`/`, `#`, `?`) no llevan `target`. `tests/test_site_external_links.py` revisa las plantillas y
  el sitio armado: un link nuevo sin la regla rompe el test.
- **8b: Descubrir no se cura por contenido** (2026-12-04, decisión del usuario). La lista muestra lo que dan los datos
  de GitHub, sin censura ni promoción; aunque haya repos discutibles (la primera búsqueda trajo, por ejemplo, un skill
  NSFW y una herramienta de extracción de credenciales), no se excluyen. `repos_excluded.yaml` es para pedidos de retiro
  de los dueños.
- **8b: la lista de Descubrir se reemplaza; sus números no** (2026-12-03). El texto de terceros (descripciones,
  `full_name`) vive en `data/discover/latest.json`, fuera de `raw/`, para que un pedido de retiro lo saque de `HEAD`;
  las estrellas de los elegidos van append-only en `discover_stars`. Lo que ya se commiteó queda en la historia de git
  (aceptado y dicho en la metodología).
- **8b: el paso corre a diario y se autocontrola** (7 días de calendario UTC desde la última búsqueda buena; rojo a
  los 10). Una poda (`kind: prune`) no cuenta como búsqueda. Sin cron nuevo ni permisos nuevos.
- **8b: cuota por recurso en `GitHub`** (`x-ratelimit-resource`): con token, la reserva de 100 de `core` cortaba la
  página 2 de la búsqueda (bucket de 30). Reserva de `search`: 2.
- **Guías: cobertura por rondas (usuario, 2026-12-02).** Tanda 1 de uso directo; después una por categoría hasta 10 por
  categoría y hasta el 80 % del catálogo; el resto, a criterio, sin analítica (medir visitas obligaría a abrir la CSP).
  El top 100 por descargas son casi todas dependencias transitivas (80 de las 100 sin guía), por eso no se sigue tal cual.
- **Resaltado en el build con tokens, no con HTML de Pygments (2026-12-02).** `tokens()` devuelve texto y clase, y la
  plantilla escapa cada token: el código nunca pasa por `Markup`. Paleta C (azul + tierra) elegida por el usuario
  aunque el tierra se acerca al naranja de Datos e IA; el resto de las variantes quedan en `build/preview-resaltado/`.
- **Cambio de conteo de PyPI (2026-08-24) como corte de cuotas, aviso variante C (usuario, 2026-11-26).** Los datos
  anteriores no se corrigen: ClickPy cuenta los `.metadata` como wheels y no hay forma de separarlos. Se avisa
  donde pega (cuotas y puntos de cuota) con †, sin otro recuadro: el de cierre provisional ya ocupa ese lugar en
  enero. En las cuatro semanas siguientes, neto de 2025, Datos e IA perdió 1,2 puntos de cuota.
- **Cierre anual: congelado manual en enero y cierre provisional mientras tanto (aceptado por el usuario,
  2026-11-12).** Automatizarlo obligaría al bot a commitear `catalog/top100.yaml` sin revisión, y un paquete
  nuevo del top sin categoría rompe `Catalog.load` y corta el deploy (entran 7 a 19 por año; 15 en 2026). Lo
  congelado no se pisa: un error obliga a borrar `data/frozen/` y regenerar. `build` calcula en vivo el año
  sin congelar (`YearView.provisional`, excluido del JSON); así no se corta el deploy. El `::warning` no
  hace fallar la corrida para no mandar un mail por día.
- **Categorías en Libraries: mezcla de A y B (decisión del usuario, 2026-11-12).** Bloques por dominio para
  ver todas con su cantidad y cuota; el ranking cruzado de las 40 va plegado en un `<details>` (sin JS).
- **Flujo simple, proyecto de una persona:** etapas en `docs/ROADMAP.md`; cada etapa = una rama
  `etapa-N-<tema>` + commit(s) + PR a `main`. **Sin issues ni OpenSpec** (CLI no instalado,
  `openspec/` ignorado por git, y su guía exige proposal/aprobación/verify/archive por change:
  demasiado peso para una persona). `to-issues` descartado por lo mismo.
- **Base visual en la Etapa 4** (decisión del usuario, 2026-11-09): cabecera, navegación, portada y
  sistema de estilos van primero, porque las páginas nuevas de esa etapa se apoyarían en una base que
  después habría que rehacer. La auditoría de accesibilidad y el pulido final siguen en la Etapa 5.
- **Local primero:** Etapas 1–4 se construyen y prueban en local (`build/` + localhost). GitHub
  Actions y Cloudflare Pages entran recién en la Etapa 5, con un primer MVP (decisión del usuario,
  2026-11-07). La arquitectura del PRD no cambia, solo el orden.
- **Diseño de la Etapa 1 (aprobado 2026-11-09):** `normalized` es una vista (dedup + la
  corrección más reciente gana), no capa física, hasta que haya una segunda fuente; la
  procedencia la sella `store` desde un `Run` que crea `cli` (`sources` no sabe si es backfill);
  `data/` se versiona desde ya; partición única `raw/<fuente>/<dataset>/year=YYYY/<run_id>.parquet`.
  Detalle y razones en `docs/design/etapa-1-tracer-bullet.md`; PRD actualizado.
- **pre-commit del producto versionado** (decisión del usuario, 2026-11-09): hooks locales con
  `uv run` (ruff check --fix, ruff format, pytest), así usan las versiones de `uv.lock`; solo
  sobre `src/` y `tests/`. El template del toolkit sigue ignorado.
- **Ficha (Etapa 1):** un mes sin datos es `None` (corte en la línea, no cero); el mes en curso va
  en un tramo punteado aparte; `build` usa `as_of` = último día con datos (no depende del reloj).
  ECharts 6.1.0 `common` vendorizado en `src/ecopy/site/static/vendor/` con SHA-256 fijo y su
  LICENSE/NOTICE (Apache-2.0).
- **Licencia MIT** (recomendada por simple y permisiva; aceptada por el usuario). Titular: `AndresPampa`.
- **Git lo opera el usuario:** todos los `git add`, `commit`, `push` y PRs los hace el usuario. El agente
  solo prepara cambios en el working tree y sugiere comandos/mensajes; nunca los ejecuta.
- **Nombre: ecopy**, subtítulo "the Python ecosystem, year by year". PyScope está tomado en PyPI;
  "State of Python" es el informe de JetBrains/PSF; "ecopython" exige permiso escrito de la PSF
  (política de marca) y el usuario no quiere burocracia. PyPI `ecopy` (librería de ecología
  abandonada) no importa: no publicamos en PyPI. `github.com/ecopy` tomado → repo bajo la cuenta del usuario.
- **Sitio pre-generado, presupuesto cero:** GitHub Actions (cron diario, repo público) → ingesta
  Python → build → Cloudflare Pages (`ecopy.pages.dev`, sin dominio pago). Datos cambian 1×/día y
  todo es de lectura → sin servidor: costo cero, CDN, SEO, menos superficie de ataque.
  FastAPI solo para una futura API pública; Supabase para Fase 4 (auth/encuestas) — su free tier
  de 500 MB no alcanza para el histórico diario.
- **Backfill desde 2016-01-22, vistas anuales desde 2017** (spike S1, confirmado por el usuario) vía **ClickPy** (agregados, usuario `play`, gratis);
  **BigQuery** solo como respaldo reproducible (cobra por bytes escaneados). Sin pedir permiso a
  ClickPy: el dato es público (PyPI/linehaul); se atribuye y se consulta con moderación.
- **Datos:** DuckDB + Parquet **append-only** particionado dentro del repo (`data/raw/` →
  `data/normalized/`; métricas se recalculan en cada build). Procedencia por fila
  (`source`, `acquisition=backfill|observed`, `captured_at`, `ingestion_run_id`). Correcciones de la
  fuente = archivo nuevo, nunca sobrescribir. Git LFS descartado; R2 como plan B.
- **Gráficos: ECharts 6 build `common`** (S4, confirmado): 195 KB brotli vs 324 KB Plotly basic,
  sin violaciones de CSP; versión fija servida desde el sitio con hash (`script-src 'self'`);
  renderer SVG; `full` solo si la vista anual pide treemap/heatmap.
- **Frontend Python-first:** Jinja2 (HTML) + ECharts (opciones generadas desde Pydantic) + SVG
  generado en Python para sparklines. Dash/Streamlit/Reflex/NiceGUI descartados (requieren
  servidor); PyScript descartado (peso). Diseño con skills `impeccable` + `dataviz`.
- **MVP:** vista anual, librerías + descargas, releases de Python, comparador simple, metodología,
  EN/ES. Estrellas de GitHub vía `stargazers/history` (S3). Trending y Seguridad → Fase 3. Ya no
  hacen falta snapshots diarios "irrecuperables": la historia se recupera; se guarda página 1 +
  `stargazers_count` por corrida.
- **Categorías (abordaje del usuario, `categorias.md` local e ignorado por git):** dominio →
  categoría, una categoría principal por librería + tags de vocabulario controlado (solo
  navegación). Detalle en PRD "Taxonomía"; lista fina se cierra en la Etapa 2.
- **Catálogo ~500:** unión del top 100 de cada año desde 2017 (evita sesgo de supervivencia) +
  lista curada por categoría en YAML. Renombres enlazados, nunca sumados.
- **Vista anual:** cuota por categoría (neutraliza inflación por CI), movers, recién llegados,
  adopción de versiones de Python, línea de tiempo del lenguaje, volumen total con advertencia.
  Año calendario UTC; año en curso = YTD vs mismo período; rankings anuales congelados con versión
  metodológica; ningún puntaje combinado.
- **Módulos:** `sources`, `store`, `catalog`, `metrics`, `site`, `cli`; `site` nunca toca `store`.
  Tests: contrato (fixtures + `httpx.MockTransport`), inmutabilidad, propiedades (Hypothesis),
  unitarios puros, snapshots, humo end-to-end.
- **Seguridad:** nunca persistir usuarios de GitHub (solo conteos); Jinja2 autoescape, sin `|safe`
  en campos externos, sin Markdown externo, solo URLs https, CSP estricta vía `_headers`; Actions
  fijadas por SHA, permisos mínimos por job, sin `pull_request_target`; si la validación falla se
  publica el día anterior con estado "Actualización fallida".
- **Tooling fuera de git** por decisión del usuario. `check_skill_symlinks.sh` acepta lo ignorado
  en `.gitignore` como local a propósito, pero sigue fallando si algo no está trackeado NI ignorado.

- **Diseño de la Etapa 2 (aprobado 2026-11-09, las 10 recomendaciones):** reobservar 7 días y
  escribir solo cambios; validar antes de escribir y, si falla, reconstruir con aviso (una corrida
  mala ganaría al leer); calidad como calendario en código (un hueco no tiene filas donde marcar);
  top 100 como archivo revisado; versiones solo con meses cerrados; módulo `pipeline`, sin comando
  `backfill`. Razones y evidencia en `docs/design/etapa-2-datos-completos.md`.

- **Diseño de la Etapa 4 (aprobado 2026-11-09, 9 decisiones):** dirección Estratos, mes en curso como
  franja (sin proyectar: con 3 días erra 31 % en p90), sparklines y comparador en cuota de PyPI (la
  correlación entre paquetes baja de 0,96 a 0,05), `repos.yaml` aparte, estrellas fuera de `ingest`.
  Categoría `other` para lo dudoso, pedida por el usuario. Razones: `docs/design/etapa-4-*.md`.

- **Etapa 5 (aprobado 2026-11-10):** `/` → `/en/` con `_redirects`; estrellas semanales (serie semanal,
  ~916 consultas contra 1.000/h del `GITHUB_TOKEN`); el bot commitea datos directo a `main`; sin el
  launcher de `impeccable`; auditoría de seguridad después de los workflows (perfil `standard`).
- **Skill `security-audit` instalado a mano** (no `npx skills add`) en `skills/security-audit`, commit
  `c1c8a8c`, MIT; notice en `skills/THIRD-PARTY-NOTICES.md`. Local e ignorado por git como el resto del tooling.
- **Marca eco-py (decisión del usuario, 2026-11-11):** las tres variantes de ChatGPT se descartaron (dos eran el logo
  de Python recoloreado, y la PSF exige permiso incluso para cambios de color; el PNG se borró). Eligió la opción
  "Guion" y pidió el nombre eco-py en todo el sitio. El favicon lleva colores fijos y nada de `<style>`.
- **Series desde la primera versión vigente (decisión del usuario, 2026-11-11):** "no mostremos cosas que no son".
  Se corta la serie y una nota dice cuántas descargas quedan fuera; los datos crudos no se tocan.
- **Movers queda por cambio de cuota** (aceptado por el usuario): por descargas, la mayor suba de 2025 quedaba cuarta.
- **3 decimales en porcentajes** (pedido del usuario): con 1 decimal las cuotas chicas salían 0,0 %.
- **Selector de tema (decisión del usuario, 2026-11-10):** el botón nombra el tema al que cambia. Sin
  elección guardada manda el sistema. `theme.js` va sin `defer` para no parpadear y la CSP no cambia.
  La paleta oscura está duplicada porque `getComputedStyle` devolvería `light-dark(...)` crudo a los
  gráficos; un test exige que los dos bloques coincidan.

## Failed Approaches
- **Restaurar una mutación con `git checkout -- archivo`** (2026-12-29): vuelve al último commit y borra los cambios
  sin commitear (se perdieron las 40 guías de la ronda 9; se recuperaron desde el scratchpad con el mismo SHA-256).
  Restaurar siempre desde una copia (`cp archivo copia.bak` antes de mutar).
- **Verificar ejemplos de la ronda 9** (2026-12-29): deltalake 1.7 deprecó el motor pyarrow de `to_pandas` (usar
  `engine="datafusion"`); trafilatura al importar dispara `DependencyWarning` de urllib3 sin PySocks (correr con
  `--with pysocks` bajo `-W error`); en `tldextract` 5.4 `registered_domain` ya cede a
  `top_domain_under_public_suffix`.
- **Verificar ejemplos de la ronda 8** (2026-12-23): scikit-image 0.26 deprecó `min_size` en
  `remove_small_objects` (FutureWarning con `-W error`): usar `max_size`, que también saca los objetos de ese tamaño.
  chardet 7 detecta bien textos cortos en latin-1 pero con confianza baja (0,11): el ejemplo lo aclara.
  pytest-timeout: el ejemplo tiene un test que falla a propósito; se verifica corriendo pytest, no con `-W error`.
- **Verificar ejemplos de la ronda 7** (2026-12-21): moviepy 2.2.1 (sin versiones desde 2025-05) dispara un
  DeprecationWarning interno con NumPy 2.5 (`Setting the shape`): ignorarlo solo a él. lightgbm 4.7 depreca
  `eval_set` (usar `eval_X`/`eval_y`); bokeh avisa si `save()` no recibe `resources`; feast pide `value_type` en
  `Entity`; et-xmlfile no tiene `write_declaration`. awscli: correr con `AWS_CONFIG_FILE=/dev/null` y
  `AWS_SHARED_CREDENTIALS_FILE=/dev/null` para no tocar la cuenta real, y probar contra `moto[server]` con
  `AWS_ENDPOINT_URL`. keyring: `PYTHON_KEYRING_BACKEND=keyrings.alt.file.PlaintextKeyring` y `XDG_DATA_HOME` en el
  scratchpad para no escribir en el llavero del sistema.
- **Verificar ejemplos de la ronda 6** (2026-12-21): tokenizers 1.0 (2026-12-15) sacó `trainers`, `encode` en
  `Tokenizer` y los offsets: ahora se hace `Tokenizer.from_pretrained(...).compile().encode(...)`; transformers sigue
  pidiendo `tokenizers<0.24`. ray falla si `TMPDIR` es el scratchpad (la ruta del socket supera 107 bytes): usar
  `TMPDIR=/tmp/claude-1000/r`. dvc con `-W error` cae por un DeprecationWarning de aiohttp (`enable_cleanup_closed`)
  interno: ignorarlo solo a él. `ruff format --check .` marca 4 `docs/design/*.md` viejos (ruff formatea código en
  Markdown): no son de esta rama.
- **Verificar ejemplos de la ronda 5** (2026-12-17): jdk4py trae una JRE recortada sin `jdk.incubator.vector` y
  Spark 4 no arranca; sirve una Temurin 21 bajada con `install-jdk` al scratchpad (Ivy guarda los jars de Delta en
  `~/.ivy2.5.2`). Ejecutar un `mongod` bajado lo bloquea el clasificador de auto mode: pymongo se verificó con
  mongomock. No hay broker AMQP local: amqp se verificó contra las firmas reales. `arcade.run()` en modo
  `ARCADE_HEADLESS` no termina con `arcade.exit()`: se manejan los cuadros a mano. flet 1.x ya no tiene
  `ElevatedButton` (`ft.Button`) y se usa `ft.run`; panel 1.11 deprecó `name=` (`label=`); scrapy 2.20 pide `mode`
  en `FEEDS`; yt-dlp necesita deno para YouTube. La documentación de Python ya no recomienda defusedxml (Expat 2.7.2+).
- **`npx modern-web-guidance retrieve` guarda en `/tmp`**, que la herramienta Read no puede leer: correrlo con
  `TMPDIR=<scratchpad>`.
- **`uv run --no-project --with X` no aísla si hay un venv activo** (2026-12-11): con `VIRTUAL_ENV` puesto (por
  ejemplo, si el runner corre bajo `uv run`) se apoya en el `.venv` del proyecto; certifi salió de ahí. Usar
  `env -u VIRTUAL_ENV uv run --isolated --no-project ...`.
- **Ejemplos de la ronda 4 que fallaban** (2026-12-11): pulp 4 ya no tiene `LpVariable(..., lowBound=)`, `LpStatus` ni
  CBC incluido (`problema.add_variable`, `pulp.COIN_CMD` con `pulp[cbc]`, `resultado.status.name`); sagemaker 3 movió
  `sagemaker.train.configs` a `sagemaker.core.training.configs` (y su propio `ModelTrainer` sigue importando el shim);
  sktime `ThetaForecaster` pide statsmodels; `pydub.export` devuelve el archivo abierto (cerrarlo); pytest-asyncio
  avisa si falta `asyncio_default_fixture_loop_scope`. Avisos internos ignorados solo por módulo: SyntaxWarning de
  pydub y sagemaker, `audioop` en pydub, numba y `Pandas4Warning` en vectorbt y pingouin.
- **Leer archivos fuera del repo con la herramienta Read** está bloqueado (`blockReadsOutsideWorkingDirectories`): por
  eso se sumó `/tmp/claude-1000` a `additionalDirectories` en `.claude/settings.local.json`.
- **Un test de seguridad de XML que pasa sin la defensa** (2026-12-10): "billion laughs", entidad externa y un
  `<!DOCTYPE>` antes de `<?xml` fallan igual en expat, así que el rechazo de `DOCTYPE` sobrevivía a la mutación. El
  caso que la prueba es un feed válido con `DOCTYPE` (sin la defensa se parsea bien).
- **DuckDB no devuelve `TIMESTAMPTZ` sin `pytz`** (2026-12-10): `fetchall()` falla con "Required module 'pytz'" aun con
  `SET TimeZone='UTC'`. Leer `epoch_us(col)` y armar el `datetime` en UTC en Python (lo usa el diseño de 8c).
- **ClickPy `pypi.projects` no sirve para releases** (2026-12-10): 409 de 800 versiones de 30 días y ninguna fila de
  litellm.
- **El RSS por proyecto de PyPI lista versiones retiradas** (spaCy 3.8.20) **y trae el email del autor** en `<author>`.
- **Ejemplos de la ronda 3 que fallaban o engañaban** (2026-12-10): `mcp` 2.x renombró `FastMCP` a `MCPServer`
  (`mcp.server.mcpserver`; el módulo viejo lanza un error con la guía de migración); `pybullet` 3.2.7 solo tiene wheels
  hasta cp311 e importa numpy sin declararla; `sentencepiece` corta con `vocab_size` mayor que lo que da el corpus;
  `pip` desde `uv run --with` choca con PEP 668 (correrlo en un `uv venv --seed`); `wandb` con `-W error` cae por un
  `DeprecationWarning` propio (importa `opentelemetry._logs`); el ortools original daba 0 sillas.
- **biopython.org "no responde" desde esta red** (2026-12-10): el DNS del proveedor lo resuelve a 127.9.9.9 (walled
  garden). Verificar con `dns.google/resolve` + `curl --resolve`: el sitio responde 200.
- **prompt-toolkit con `create_pipe_input`:** mandar `"bu\t\r"` de una vez no completa; hay que espaciar las teclas.
- **`pkill -f "<ruta del scratchpad>"` mata la propia shell** (2026-12-03): el patrón aparece en la línea de comando
  del `bash -c`. Usar `pkill -f "[e]copy serve"` (el corchete evita que el patrón se encuentre a sí mismo).
- **Mutantes que sobreviven por datos de test demasiado limpios** (2026-12-03): la marca "en el catálogo" sin
  `.lower()` pasaba porque los nombres del test ya estaban en minúsculas; `isinstance` en vez de `type(...) is` pasaba
  porque ningún caso mandaba un `bool` donde va un `int`. Probar con mayúsculas mezcladas y con `True`/`False`.
- **Ejemplos de guías que parecían bien y fallaban al correrlos** (2026-12-02): `coverage` medía 0 líneas (el código ya
  importado no se traza); `joblib` con `factorial(2000)` choca con el límite de 4.300 dígitos de `str(int)`; Plotly
  Express exige numpy y pandas; `starlette.testclient` con `httpx` avisa que se use `httpx2`; PyJWT avisa por claves
  HMAC cortas. Correr siempre con `-W error`.
- **Calificadores de la búsqueda de GitHub que se ignoran sin error:** `mirror:false` e `is:template` dan el mismo total
  que sin ellos; `template:false` sí filtra. Filtrar en código.
- **Pygments normaliza `\r`** (Hypothesis lo encontró): sin la verificación, el ejemplo cambiaría al resaltarse.
- **`catalog refresh` tal como estaba congelaría en enero un ranking viejo:** solo volvía a pedir el año en curso,
  así que el 2026 guardado quedaba como el de la última corrida manual (el 9/11). Medido el 12/11 sobre una copia:
  en 3 días ya salía `psutil` y entraba `python-multipart`. Además, el 1 de enero pediría el año nuevo sin datos y
  `top_projects` cortaba con "top 100 incompleto". Las dos cosas quedaron corregidas en la Etapa 7.
- **"Primera subida que figura en PyPI" no es "primera versión de la librería":** PyPI no lista versiones borradas.
  De 500 paquetes, 50 tienen descargas anteriores; en unos es un nombre reusado (`uv`, `mcp`, `openai` con una `0.1`
  de 2018) y en otros el mismo proyecto con versiones viejas borradas (`atomicwrites`, 285 M de descargas previas).
  Recortar las 50 borraría historia real: por eso el umbral de 100 descargas por día (`catalog.TRACE_DAILY`).
- **Las capturas por CDP a menos de ~1 s salen a mitad de la animación de ECharts:** la línea de `openai` parecía
  cortarse en 2024 y las barras no coincidían con la tabla. Esperar o usar `--virtual-time-budget`.
- **El entorno de GitHub se tiene que llamar exactamente como en el workflow:** con los secretos en `prd`
  y `environment: production`, GitHub creó `production` vacío al correr y wrangler falló con "necessary
  to set a CLOUDFLARE_API_TOKEN". Los secretos no se copian entre entornos: hay que volver a cargarlos.
- **Un fixture de git que reusa el bare como `origin` no prueba el push con token:** `git push origin`
  pasaba igual que `git push "$REMOTE"`. En `tests/test_workflows.py` el `origin` del clon apunta a una
  ruta inexistente, como queda en Actions con `persist-credentials: false`. Lo reveló una mutación.
- **Sandbox de la auditoría:** un `--tmpfs /tmp` de `bwrap` sin `--size` deja escritura sin tope (no
  cuenta para `RLIMIT_AS`); lo detectó el reconocimiento y se corrigió antes de cazar. Las herramientas
  quedaron en `~/security-audit-skill/ecopy/run-1/tools/` (`sandbox.sh`, `promote.py`, generadores).
- **Medir desborde con `scrollWidth > innerWidth` no sirve con barra de desplazamiento clásica:**
  `innerWidth` la incluye y tapa desbordes de hasta 15 px. Usar `clientWidth` y
  `Emulation.setScrollbarsHidden`; sin eso, las capturas por CDP a 390 px salen recortadas a 375.
- **Consultas grandes a ClickPy devuelven resultados parciales sin error** (usuario `play`:
  `read_overflow_mode=break` a 10.000 M filas leídas, `result_overflow_mode=break` a 1.000 filas de
  resultado, `readonly=1`). Siempre verificar `X-ClickHouse-Summary` (`read_rows` vs
  `total_rows_to_read`) y < 1.000 filas; leer tablas grandes por rangos de `project` (filtrar por
  fecha no reduce lo leído). Ver `docs/spikes/s2-clickpy-versiones-python.md`.
- **Más trampas de ClickPy (S5):** `pypi_downloads_per_day` es SummingMergeTree con partes sin
  fusionar → hay filas duplicadas por (paquete, día): siempre `GROUP BY` + `sum(count)`. El
  resumen sale con el primer bloque (`result_bytes`=0) salvo `wait_end_of_query=1`. El límite de
  10 MB no corta fiable (lotes de ~13 MB llegaron completos): lotes ≤ 50 paquetes en modo array +
  cuadre contra sumas de control del servidor. Paginar 1 fila por (paquete, día) = 1.659 consultas:
  usar arrays (10 consultas). `python_minor` trae comas/barras: separadores de control y
  `split("\n")`, no `splitlines()`. Ver `docs/spikes/s5-parquet-backfill.md`.
- Ejecutar el launcher `skills/impeccable/scripts/impeccable` fue bloqueado por el clasificador de
  permisos (descarga un binario desde GitHub Releases, verificado por SHA-256). No se ejecutó;
  el skill funciona sin él leyendo PRODUCT.md/DESIGN.md. Requiere autorización del usuario.
- Nombres descartados: PyScope (PyPI), State of Python (JetBrains/PSF), pytonic (PyPI, GitHub,
  app iOS homónima; se lee como typo de "pythonic"), ecopython (permiso PSF).

- El commit `0c00df2` (ya en `main` por PR #3) tiene como asunto una ruta de archivo: se usó `-m`
  con la ruta en lugar de `-F`. No se reescribe. Mismo cuidado que el caso siguiente.
- El commit `46bc2dd` quedó sin línea de asunto (el cuerpo del mensaje se aplanó en una sola
  línea). No se reescribe: ya está mergeado en `main`. Para mensajes multilínea usar
  `git commit -F archivo` o el editor, no `-m` con el texto pegado.

- **pre-commit pasa los archivos por nombre y ruff ignora `extend-exclude`**: la primera corrida
  reformateó los scripts de `docs/spikes/` (restaurados con `git restore`). Por eso
  `force-exclude = true` en ruff y `files: ^(src|tests)/` en `.pre-commit-config.yaml`.

- **El replay de fixtures no ejecuta SQL:** cambiar `sum(count)` por `max(count)` no rompe los
  tests de contrato. Lo atrapa en producción el cuadre (`ChecksumMismatch`, verificado contra
  ClickPy real con 21 filas duplicadas). Al cambiar consultas: regrabar con
  `uv run python tests/fixtures/clickpy/record.py` y probar contra ClickPy real.

- **Un test de humo no prueba seguridad por sí solo:** un nombre con `/` no ejercitaba el caso de
  un proyecto llamado exactamente `..`; lo reveló una mutación. Probar mutaciones en defensas.

- **Mutaciones con arnés roto:** en una copia, `test_version_command` falla si `.venv/bin` no está
  en el `PATH`, y con `-x` todas las mutaciones salían "rojas" sin probar nada. Las 24 reportadas
  en la Etapa 2 no eran válidas; al repetirlas sobrevivían 2. Siempre exigir verde sin mutar.

- **Dos conclusiones de spikes que no se sostienen (S7):** "no hay huecos propios de un paquete"
  (S1, con 5 paquetes): 369 de 500 tienen días sin filas, y no son huecos de la fuente. "La
  diferencia entre versiones y total es carga en vivo" (S2): aparece en meses cerrados.

- **`pkill -f '<patrón>'` desde el mismo Bash mata esa shell** (el patrón aparece en su propia línea
  de comandos). Guardar el PID del proceso y usar `kill $PID`.

- **GitHub sin token comparte 60 consultas/h por IP:** con la muestra de S8 se agotaron y `ecopy stars`
  se detuvo bien con `rate_limited`. Para probar, esperar al `reset` que da `/rate_limit`, que no consume.

- **En `library.html`, una macro no puede llamarse `status`:** tapa la variable `status` del
  contexto. Por eso es `period_status`.

## Files & Pointers
- `README.md` — propósito, tecnologías y 4 diagramas Mermaid (datos, actualización diaria, módulos, del
  cambio a producción). Si cambia el flujo o una dependencia entre módulos, actualizarlos.
- `docs/ROADMAP.md` — etapas y slices de la etapa en curso.
- `docs/design/etapa-1-tracer-bullet.md` — interfaces, seams y tests de la Etapa 1.
- `docs/design/etapa-2-datos-completos.md` — diseño y evidencia de la Etapa 2.
- `docs/design/etapa-3-vista-anual.md` — diseño y evidencia de la Etapa 3.
- `docs/design/etapa-4-librerias-y-comparador.md` — diseño y evidencia de la Etapa 4.
- `docs/design/etapa-8-fuente-de-informacion.md` — Etapa 8 (8a detallada; 8b y 8c de alto nivel), evidencia de
  fuentes y cambios por revisión e implementación.
- `catalog/library_guides.yaml` — guías curadas de las fichas (para qué sirve, ejemplo, docs); se validan en
  `catalog.py` (`_read_guides`) y se dibujan en `library.html`. `build/preview-guias/` (ignorado): capturas.
- `src/ecopy/site/code.py` — resaltado de los ejemplos (tokens con clase); `build/preview-resaltado/` (ignorado): variantes.
- `catalog/python_highlights.yaml` — destacados curados por versión; `src/ecopy/python_info.py` arma la vista.
- `src/ecopy/sources/peps.py`, `sources/endoflife.py`, `text.py` (`clean_text`) — fuentes de referencia.
- `build/preview-etapa-8/` (ignorado) — vistas previas A/B/C de `/python/` y capturas finales.
- `DESIGN.md`, `PRODUCT.md` — sistema visual y contexto para `impeccable`.
- `build/preview-etapa-4/` (ignorado) — vistas previas de las tres direcciones visuales.
- `data/frozen/year=YYYY/methodology=N.json` — años cerrados congelados (`ecopy freeze`).
- `catalog/` — `taxonomy.yaml` (40 categorías), `libraries.yaml`, `repos.yaml`, `python_releases.yaml`, `top100.yaml`
  (generado).
- `catalog/series_start.yaml` — inicio de serie de 35 librerías (generado por `ecopy catalog starts`).
- `src/ecopy/sources/pypi.py` — primera subida vigente de un paquete (API JSON de PyPI).
- `build/preview-logo/` (ignorado) — las dos rondas de opciones de logo.
- `data/runs/*.json` — registro por corrida; `revised_rows` mide correcciones de ClickPy.
- `src/ecopy/` — `sources/clickpy.py`, `sources/github.py`, `store.py`, `catalog.py`, `quality.py`, `validate.py`,
  `pipeline.py`, `metrics.py`, `site/`, `cli.py`, `models.py`.
- `tests/snapshots/` — HTML esperado; regenerar con `UPDATE_SNAPSHOTS=1 uv run pytest tests/test_site.py`.
- `docs/spikes/` — informe (`sN-*.md`) + script reproducible (`sN_*.py`) por spike: S1 cobertura,
  S2 versiones de Python, S3 estrellas, S4 ECharts vs Plotly, S5 Parquet + backfill, S7 correcciones
  y umbrales.
- `categorias.md` (raíz, ignorado por git) — abordaje de categorías del usuario; ya volcado al PRD.
- `build/` (ignorado) — limpiado el 2026-12-23; solo queda `auditoria-catalogo.md`. Las salidas de los spikes se
  regeneran con su script.
- `docs/prd.md` — PRD vigente (fuente funcional para issues e implementación).
- `brainstorming.md` — documento funcional original (desactualizado; ignorado por git).
- `.gitignore` — qué tooling queda local.
- `skills/impeccable/` — skill de diseño frontend (v4.8.0, commit `c3bb418`); notice en
  `skills/THIRD-PARTY-NOTICES.md`. `scripts/data/font-index.json` pesa 1.1 MB (choca con el
  límite de 1024 KB del pre-commit si se adopta).
- Memoria persistente del agente: `ecopython-brainstorm-decisions`, `user-owns-git-operations`.

## Resume Setup
- Producto: `uv sync` · `uv run pytest` · `uv run ruff check . && uv run ruff format --check src tests`
  · `uv run ecopy ingest|validate|freeze|build|serve|stars|catalog --help`. Paquete en `src/ecopy/` (build backend `uv_build`), tests en `tests/`.
- Checks del toolkit: `scripts/bash/check_skill_symlinks.sh`, `check_hook_parity.sh`,
  `check_agent_parity.sh`; tests: `python3 scripts/hooks/test_<nombre>.py` (sin pytest).
- Spikes: scripts con dependencias inline (PEP 723), `uv run docs/spikes/<script>.py`. ClickPy:
  `https://sql-clickhouse.clickhouse.com/?user=play` (ver límites en Failed Approaches). S4 usa
  Google Chrome headless (`/usr/bin/google-chrome`).
- Git: el agente NUNCA hace add/commit/push/PR; entrega comandos, mensaje (`git commit -F`) y texto de PR.
  Commits agrupados: no uno por slice; seguir de corrido y entregar un commit al terminar lo pedido.
- Auditoría de seguridad: salida y herramientas en `~/security-audit-skill/ecopy/run-1/` (fuera del repo).
  Una segunda corrida del skill usaría `run-2` y leería el ledger y `findings.json` de `run-1`.
- Suggested skills: para la Etapa 1+ `tdd`, `codebase-design`;
  para diseño `impeccable` + `dataviz`; `handoff-doc` al cerrar.

---

## Session Log
> Sesiones anteriores al 2026-11-09: `docs/HANDOFF-ARCHIVE.md`.

### 2026-11-09 — Diseño de la Etapa 1 aprobado
Con `codebase-design`: interfaces de `sources.ClickPy`, `store.Store`, `metrics.library_view`,
`site.render_site` y `cli` (`ingest`/`build`/`serve`), seams y tests por módulo, 6 slices TDD.
Usuario aprobó las tres decisiones (normalized como vista, procedencia sellada por `store`,
`data/` versionado) → PRD (Módulos, Datos) actualizado.

### 2026-11-09 — Slice 1 (esqueleto) en verde
TDD: test de humo `ecopy --version` (RED: falta `ecopy.cli`) → `src/ecopy/cli.py` con argparse
(GREEN). `pyproject.toml` con `uv_build`, script `ecopy`, grupo dev (pytest 9.2, hypothesis,
ruff 0.17), config de ruff (excluye spikes y tooling). Sin dependencias de runtime todavía: cada
slice agrega las suyas. `pre-commit` del producto queda pendiente de decisión.

### 2026-11-09 — pre-commit del producto
Usuario aceptó versionar pre-commit: `.pre-commit-config.yaml` con hooks locales vía `uv run`
(ruff check --fix, ruff format, pytest), `pre-commit` en el grupo dev, fuera de `.gitignore`.
Primera corrida reformateó los spikes (pre-commit saltea `extend-exclude`): restaurados, y se
agregó `force-exclude` + `files: ^(src|tests)/`. `pre-commit run --all-files` en verde.

### 2026-11-09 — Slice 2 (`sources.clickpy`) en verde
TDD en 8 ciclos: `ClickPy(client, sleep=...).daily_downloads(projects, start, end)`. Consultas con
etiqueta (`/* ecopy:daily */`, `/* ecopy:checksums */`) para que el replay no dependa del SQL.
Mutaciones: quitar el control de lectura parcial o el cuadre rompe tests; `sum`→`max` no (replay),
pero contra ClickPy real da `ChecksumMismatch`. Fixture real: `fastapi` enero 2024 (31 días,
35.561.750 descargas, confirmado con consulta independiente). Agregado `httpx` como dependencia.

### 2026-11-09 — Slice 3 (`store`) en verde
TDD: `Store(root).append(batch, run)` y `.daily_downloads(projects)`. Se revisan todos los destinos
antes de escribir (sin archivos sueltos) y `os.link` impide pisar aun en carrera. El test "una
captura posterior corrige" pasó antes de implementar (el orden de archivos lo favorecía); lo
protege "el orden de escritura no decide", confirmado por mutación. `Run` valida id seguro como
nombre de archivo y `captured_at` con zona. Agregados `pyarrow` y `duckdb`.

### 2026-11-09 — Slice 4 (`metrics.library_view`) en verde
TDD en 7 ciclos + 5 propiedades con Hypothesis: serie mensual contigua hasta `as_of`, totales por
año (2016 parcial, año en curso YTD), último mes cerrado con datos. Decisión: un mes sin datos es
`None`, no 0 (el PRD no interpola huecos; en el gráfico es un corte). Agregado `pydantic`.

### 2026-11-09 — Slices 5–6: Etapa 1 completa en local
`site.render_site` (Jinja2, EN/ES, ECharts vendorizado con hash, `_headers`, snapshots) y `cli`
(`ingest`, `build`, `serve`). Corrida real de `fastapi` (2.891 días). Chrome headless: SVG dibujado,
sin violaciones de CSP (control positivo inyectando un script inline), tooltip con mes en curso,
sin desborde a 390 px, modo oscuro. Mutaciones: 2 sobrevivieron (proyecto `..`, salida con paquete
desconocido) → tests agregados. Paleta validada con el script de `dataviz`. Agregado `jinja2`.

### 2026-11-09 — Etapa 1 mergeada
Usuario mergeó el PR #3 (`909a376`, merge sin squash: `0c00df2` queda con su asunto incorrecto).
ROADMAP: Etapa 1 en *Shipped*, Etapa 2 como próxima. Sin código en curso.

### 2026-11-09 — Etapa 2 implementada en local
Diseño con `codebase-design`; usuario aprobó las 10 recomendaciones (PRD actualizado). Medido S7: 0
de 1,66 M de filas corregidas en ~40 h, umbrales de `validate`, lectura sin compactar. TDD de corrido:
`quality`, estados de período, store multi-dataset con escritura de cambios, fuentes nuevas, `catalog`,
`validate`, `pipeline`, aviso "Actualización fallida". Agregado `pyyaml`. Catálogo de 500 con borrador
del agente. Corrida real, Chrome headless sin violaciones de CSP y 24 mutaciones detectadas. Caída de
PyPI desde 2026-08-25 detectada al ampliar la medición: abierta. Sin commit: lo hace el usuario.

### 2026-11-09 — Etapa 2 mergeada; diseño de la Etapa 3 propuesto
Usuario mergeó el PR #4 (`5d184fc`). `docs/design/etapa-3-vista-anual.md` con evidencia medida sobre
`data/` y 6 decisiones, a la espera de aprobación. ROADMAP: Etapa 2 en *Shipped*; sus dos pendientes
pasan a la Etapa 3. Hallazgo: "Infraestructura base" domina los movers y el trío de Cloudflare sube
y baja lo mismo en 2025 y 2026.

### 2026-11-09 — Etapa 3 implementada en local
Usuario aprobó las 6 decisiones (PRD actualizado). `python_releases.yaml` verificado contra
endoflife.date y python.org; `year_view`, `ecopy freeze`, páginas por año EN/ES con 3 gráficos. Corrida
real sobre una copia para no congelar antes de revisar el catálogo. Corrección: las 24 mutaciones de
la Etapa 2 no eran válidas (arnés roto); con el arnés corregido, 5 de 54 sobrevivían y ahora tienen test.

### 2026-11-09 — Etapa 3 mergeada y años congelados
PR #5 mergeado. `ecopy freeze` corrido a pedido del usuario: 9 años en `data/frozen/`, sin commit y
con el catálogo sin cambios. Build completo en verde. Ingest del mismo día: 0 filas nuevas, esperado.
Próximo: diseño de la Etapa 4. El usuario aprobó traer la base visual a esa etapa y creó la rama.
Ramas locales de las Etapas 0–3 borradas tras confirmar que estaban mergeadas; las remotas quedan
para el usuario, porque borrarlas es un push. README y ROADMAP actualizados.

### 2026-11-09 — Etapa 4 implementada en local
Usuario aprobó las 9 decisiones y pidió una categoría "Otros". Vista previa de tres direcciones con
datos reales; ganó Estratos. TDD de corrido: `render.py` separado en `i18n`, `charts` y `svg`; base
visual; `repos.yaml` (486 con repo, 459 únicos); 176 librerías con tags; 7 pasan a `other` y
`data/frozen/` se regeneró; catálogo, dominios, categorías, comparador, releases, adaptador de GitHub y
`ecopy stars`. Mutaciones: 4 de 41 sobrevivían y ahora tienen test. Prueba real sin token sobre
`astral-sh/uv`: 163 semanas, suma = conteo. Sin commit: lo hace el usuario.

### 2026-11-10 — Corrida real de estrellas completa
Tres corridas con token: 4.000, 4.000 y 2.342 consultas, 1 h 30 cada una de las dos primeras (unos
1,35 s por consulta, no 1 s). Otra corrida previa sin token se cortó en 50 consultas y se solapó 14 s
con la primera, sin daño: el store no reescribe lo que ya tiene. 459 repos completos y 0 fallidos.
`--budget` cuenta también los `observed` de los repos ya completos (unas 2 consultas por repo). 9 repos
movidos: corregidos en `repos.yaml` y 8 bajados de nuevo con `--repo` (165 consultas); `pypdf2` pasa a
compartir repo con `pypdf`. Quedan 458 repos únicos. Build con estrellas: 486 fichas con repo, 14 sin él.
Los tests se corren con `uv run pytest`: con `.venv/bin/python -m pytest` falla el del comando `ecopy`
porque el ejecutable no está en el PATH.

### 2026-11-10 — Etapa 4 mergeada; próximos ajustes visuales
PR #6 (código y años congelados) y #7 (estrellas y nombres de repos corregidos) mergeados; `main` =
`bd4affe`. El usuario hizo el chequeo visual y encontró cosas para arreglar: las detalla en la próxima
sesión, en la rama `etapa-4-ajustes-visuales`. README y ROADMAP actualizados.

### 2026-11-10 — Ajustes visuales de la Etapa 4
A pedido del usuario: selector de tema Pythonista/Pythoneer con elección persistente, créditos en el pie
(GitHub, Instagram y código fuente), marca de la cabecera alineada con el contenido y comparador vacío
sin eje suelto. TDD para lo que sale en el HTML y Chrome por CDP para el comportamiento del JavaScript,
porque el proyecto no tiene runner de JS. El launcher de `impeccable` no se ejecutó. Sin commit.

### 2026-11-10 — Ajustes mergeados; ingest real y propuesta de la Etapa 5
PR #8 mergeado (`b4bc017`). `ecopy ingest` real en 7,5 s: 500 + 1 filas nuevas, 0 corregidas, datos hasta
2026-11-09; cierra el pendiente de la Etapa 2, aunque una sola corrida no mide correcciones a lo largo
del tiempo. Relevado lo que falta para publicar; la propuesta espera aprobación. Sin código nuevo.

### 2026-11-10 — Etapa 5: slices 1-4 y auditoría de seguridad
TDD de corrido: `_redirects`, 404 EN/ES (y `ecopy serve` las sirve), favicon, descripción, canonical,
hreflang, sitemap y robots; metodología EN/ES con fechas tomadas de `quality.py`; accesibilidad medida
en Chrome (contraste sin fallas; desbordes a 320 px, objetivos táctiles y salto al contenido
corregidos); workflows con tests de garantías y 8 mutaciones detectadas. Auditoría con el skill de
Cloudflare: sandbox `bwrap` propio y promotor de artefactos; 2 olas de cazadores, 3 críticos, fases 3 y 5
independientes. El hallazgo más relevante es de diseño de `update.yml` (dispatch en otra rama llega a
`main` y a producción), que depende de la configuración de GitHub. Sin commit.

### 2026-11-10 — Arreglos de la auditoría de seguridad
TDD de corrido sobre los 4 puntos. (1) `ClickPy`: `MalformedResponse` (`SourceError`) para resumen
inválido en `_query` y cuerpos con otra forma vía `_parsing`; `ingest` registra `internal_error` y relanza.
(2) `update.yml`: `if` de `main` en update y deploy, checkout `ref: main` con `persist-credentials: false`,
push por `$REMOTE` (URL con `github.token`, solo en ese paso) y guarda de un solo commit; el script se
prueba ejecutándolo contra un bare local. (3) `github.py`: `retry-after` > 120 s, negativo, no finito o
ilegible → `RateLimited` (la doc de GitHub advierte bloqueo si se reintenta estando limitado); `deadline`
+ `clock`, `ecopy stars --max-minutes 25`, `timeout-minutes: 30` del paso. (4) Consulta de solo lectura a
ClickPy: 0 filas con 0x1e/0x1f (ni tab/salto) en `python_minor`; la validación de 3 campos ya la da el
punto 1 y la codificación queda para después (ver Next Steps). 20 mutaciones, todas detectadas tras sumar
2 casos (resumen en `known_projects`, token a nivel job). Chrome: 48 combinaciones sin fallas.

### 2026-11-10 — Etapa 5 mergeada (PR #9)
El usuario hizo el commit único (`1622537`) y mergeó el PR #9; `main` = `b48ceb3`. Queda S6 y el primer
deploy. Este handoff y el ROADMAP se actualizaron sobre `main` sin commit.

### 2026-11-10 — MVP publicado
S6 hecho por el usuario. El primer deploy falló por el entorno `prd` (ver Failed Approaches); con
`production` configurado y "Re-run failed jobs" salió bien. Chequeos contra `ecopy.pages.dev` sin fallas.
Etapa 5 pasa a Shipped en el ROADMAP.

### 2026-11-10 — README con propósito, tecnologías y arquitectura
PR #10 mergeado; ramas viejas ya borradas. README reescrito: propósito (mirada global y holística del
ecosistema), estado publicado, 4 diagramas Mermaid y tabla de tecnologías; BigQuery aclarado como respaldo
no implementado. Diagramas renderizados con Mermaid 11.4.1 en Chrome, claro y oscuro, a 830 px. Al relevar
el flujo apareció que `update.yml` no congela años: ver Next Steps. Sin código nuevo.

### 2026-11-10 — Cierre de sesión: pedidos para la próxima
PR #11 mergeado (`fbcb3b6`). El usuario fijó el orden: logo con `impeccable`, rankings de mayor a menor y, como
slice aparte, los errores de gráficos; después el plan. Anotadas dos ideas a futuro: más fuentes con scraping
y las mejoras de cada release de Python. Relevado sin cambiar código: catálogo y categorías ya están
ordenados por descargas, así que falta saber dónde lo vio mal el usuario. Sin código nuevo.

### 2026-11-11 — Etapa 6: logo eco-py, rankings, inicio de series y decimales
Rama `etapa-6-logo-y-rankings`. Logo en dos rondas con `impeccable` (sin launcher); el usuario eligió el guion-serpiente
y el nombre eco-py. Rankings: se ordenaron dominios, categorías por dominio e índice del comparador. El "error" de
`openai` desde 2018 eran descargas reales de una versión `0.1` borrada: adaptador de PyPI, `ecopy catalog starts` y
corte de la serie con nota. Porcentajes con 3 decimales. TDD de corrido, mutaciones y Chrome por CDP. Sin commit.

### 2026-11-12 — Etapa 6 mergeada; pedido de categorías en Libraries
El usuario hizo el commit y el PR #12; `main` = `c649051`. Pidió ver todas las categorías en Libraries con
enlace a sus estadísticas y marcó que "Explore by domain" no está de mayor a menor. Relevado sin cambiar
código: el orden ya es por cuota pero la portada muestra cantidad de librerías, y producción todavía no
tiene la Etapa 6. Decidido: ese arreglo y el cierre anual van juntos en un commit. README, ROADMAP y handoff
actualizados sobre `main`, sin commit.

### 2026-11-12 — Etapa 7: categorías en Libraries, cuota en la portada y cierre provisional
Rama `etapa-7-categorias-y-cierre-anual`. Producción todavía sin la Etapa 6. Tres opciones de categorías con
`impeccable` (sin launcher) y datos reales; el usuario pidió mezclar A y B. Cierre anual con evidencia: manual
en enero + cierre provisional; aceptado. TDD de corrido, 25 mutaciones detectadas, Chrome por CDP y capturas
con `--virtual-time-budget`. Vista previa de las opciones en `build/preview-etapa-7/` (ignorado). Sin commit.

### 2026-11-12 — Etapa 7 mergeada; pipeline explicado; estáticos con versión
El usuario mergeó el PR #13. Se le explicó el pipeline: `ci.yml` no publica; solo `update.yml` (cron diario,
lunes con estrellas, o a mano) hace ingesta → build → commit de `data/` → deploy, así que un merge sale con la
corrida siguiente. Producción seguía sin la Etapa 6. El logo raro era local (`ecopy serve`): HTML nuevo con CSS
viejo en caché. Arreglo con `?v=<hash>` en los estáticos y `no-cache` en `serve`, con TDD. Sin commit.

### 2026-11-15 — Estáticos con versión mergeados; cierre de sesión
El usuario mergeó el PR #14 (`8ca1525`). Producción ya tiene las Etapas 6 y 7; las corridas diarias del 13 al 15
funcionaron, unas 7 horas después de las 05:23 UTC. `.wrangler/` no aparecía en `git status` porque el usuario
lo agregó al `.gitignore` en el commit de la Etapa 7. Token fine-grained renovado por el usuario: solo sirve
para su push local por HTTPS. Los workflows usan `github.token` y los secretos de Cloudflare, así que no hubo
que cambiar nada en el repo ni en Secrets. README, ROADMAP y handoff actualizados sobre `main`, sin commit.

### 2026-11-26 — Caída del 2026-08-25 explicada; aviso en cuotas (variante C)
La sesión del 16/11 había encontrado la causa (blog de PyPI), corregido la discontinuidad y la metodología, y
armado tres vistas previas en `build/preview-aviso/`, sin pasar al handoff. Hoy el usuario eligió la C: nota con †
y marca en columnas, en la vista anual y en la portada, con TDD (5 tests de sitio). Producción verificada: CSS con
versión, corridas diarias y dos de estrellas (18,4 min). Sin commit: lo hace el usuario.

### 2026-11-26 (2) — PR #15 mergeado; ideas para la próxima etapa
El usuario mergeó el PR #15 (`bdfaeec`). Pidió planificar cuatro ideas (novedades de cada versión de Python, fecha
de actualización visible, nuevas fuentes, repos de GitHub en Python), anotadas en *Ideas para la próxima etapa*. La
fecha de actualización ya está en el pie. Prompt de arranque en `build/proximo-prompt.md`.

### 2026-11-27 — Etapa 8 planificada (sin código)
Alcance cerrado con `grill-me`: 8a `/python/` (destacados curados 3.10–3.15 + PEPs + endoflife.date, "datos hasta"
en la portada), 8b `/discover/` (búsqueda de GitHub, jueves), 8c releases del catálogo. Fuentes investigadas con
evidencia (tabla en el diseño); libraries.io, RSS de PyPI y Hugging Face descartadas; OSV queda para una etapa de
seguridad. `design-reviewer` pidió REVISE (bloqueante: `runs/reference-*.json` rompía `build`); cambios incorporados.
Producción todavía sin el PR #15 a la hora de la sesión (sale con la corrida del 27).

### 2026-11-30 — Etapa 8a implementada (sin commit)
Diseño aprobado; revisión de octubre de 2027 fijada para decidir si endoflife.date pasa a mandar. TDD de punta a
punta: `_Snapshot` en store (test de esquema de los 5 datasets actuales primero), adaptadores de PEPs y
endoflife.date, `check_peps`/`check_cycles`, `ingest_reference` con presupuesto de 7 días, destacados en catalog,
`python_view` puro, variante A elegida entre tres vistas previas y línea "Datos hasta" en la portada. Primera captura
real versionada. 571 tests, 31/31 mutaciones, CSP limpia en 20 combinaciones. PR #15 confirmado en producción.

### 2026-12-01 — Guías de librerías (sin commit)
El usuario mergeó el PR #16 (Etapa 8a) y pidió, antes de seguir con 8b, que las fichas expliquen cada librería:
para qué se usa, qué resuelve, por qué sirve y un ejemplo orientativo. TDD: `LibraryGuide` y validación en
catalog, `GuideView` en la vista, sección en `library.html`, i18n y metodología. 31 guías redactadas por el agente
(pendientes de revisión del usuario). 592 tests, 13/13 mutaciones, CSP limpia. Prompt de la próxima sesión en
`build/proximo-prompt.md`.

### 2026-12-02 — Guías tanda 1, resaltado y diseño de 8b (sin commit)
Arranque: las guías ya estaban en `main` (PR #17); producción sin la corrida posterior a los merges. `grill-me`:
tanda 1 de 30 de uso directo, objetivo de 10 por categoría y 80 % del catálogo, resaltado sí. TDD de `code.tokens`
(propiedad de ida y vuelta, que encontró el `\r`), plantilla y CSS; variantes A/B/C con `impeccable` (sin launcher),
el usuario eligió C. 30 guías redactadas, ejemplos corridos aislados y enlaces verificados. 600 tests, 11/11
mutaciones, CSP limpia en 24 combinaciones. 8b: evidencia (búsqueda real, AUP y términos de GitHub), diseño detallado,
`design-reviewer` REVISE → incorporado. README y ROADMAP actualizados.

### 2026-12-02 (2) — PR #18 mergeado; 8b aprobado; ronda 2 de guías (sin commit)
El usuario aprobó el diseño de 8b y eligió el canal de retiros (issue con la etiqueta `retiro`); el documento lo dice.
Ronda 2: 40 guías, una por categoría, con TDD (`SECOND_ROUND`). Ranking por descargas de 2026: DuckDB sobre
`data/raw/clickpy/downloads_daily/year=2026/*.parquet`, la captura más reciente por (paquete, día), agrupado por la
categoría de `libraries.yaml` y salteando las que ya tienen guía. Al probar streamlit con `AppTest`, un `narwhals.py`
de ejemplos en el mismo directorio tapó la librería real: correr cada ejemplo desde un directorio propio.

### 2026-12-03 — Ronda 2 mergeada (PR #19); Etapa 8b implementada (sin commit)
PR #19 mergeado. Producción verificada con la corrida del 2026-12-03 (8a y guías hasta el PR #18). 8b implementada
con TDD en `etapa-8b-descubrir`, en el orden del diseño (cuota → `select` → store/`ingest_discover` → CLI/workflow →
vista/sitio → PRD). Fixture de búsqueda recortado de una respuesta real y anonimizado (`example-owner/sample-repo`).
Prueba real sin token en el scratchpad: 2 páginas, 200 candidatos, 50 elegidos. La navegación en móvil baja de línea con
5 entradas (antes desbordaba 7 px en español). 753 tests, ruff limpio, 30 de 30 mutaciones en rojo.

### 2026-12-04 — 8b mergeada (PR #21) y primera búsqueda real
El usuario mergeó el PR #21 y corrió `update` con `discover`. Hubo dos búsquedas buenas (01:38 y 02:26 UTC, el workflow
se disparó dos veces); la tercera corrida en cola no busca porque la lista es fresca. Producción: `/en/discover/`,
`/es/discover/` y el bloque de la portada con la lista. Revisados los 50 repos: el usuario decidió no excluir ninguno
por contenido. Etiqueta `retiro` pendiente (opcional); la plantilla ya se ve al abrir un issue.

### 2026-12-04 (2) — Etiqueta `retiro` creada; links externos en pestaña nueva (sin commit)
El usuario creó la etiqueta `retiro` (la plantilla la aplica) y mergeó el PR #22. Pidió que todo link externo abra en
una pestaña nueva y fijó el orden: links → ronda 3 de guías → diseño de 8c. Implementado con TDD: 15 links en 6
plantillas, aviso oculto por página con `aria-describedby`, 4 tests nuevos, 760 en verde, ruff limpio, 8 de 8
mutaciones en rojo con el árbol restaurado. En el sitio real armado (1124 páginas): 4914 links externos, 0 fuera de la
regla, ninguna página sin aviso.

### 2026-12-09 — Links externos mergeados (PR #23); ronda 3 calculada
El usuario mergeó el PR #23. Producción: guías de la ronda 2 visibles (`/es/library/pygame/` con "Para qué sirve");
los links externos todavía no (la corrida diaria del 2026-12-09 fue antes del merge). Ranking de la ronda 3 calculado
(lista en Next Steps); el usuario pidió cerrar la sesión antes de redactar. Prompt de la próxima sesión en
`build/proximo-prompt.md`.

### 2026-12-10 — Guías, ronda 3 (sin commit)
Producción revisada el 2026-12-09 21:57 UTC: todavía sin los links externos del PR #23 (sale con la corrida diaria
siguiente). Ranking recalculado: igual. TDD: `THIRD_ROUND` en rojo, después las 40 guías. Los 40 ejemplos corrieron
aislados con `-W error`, varios contra servicios simulados (moto para S3, cluster simulado de librdkafka, servidor de
pymodbus, JVM de jdk4py para py4j, cliente MCP por stdio, Qt offscreen, gradio con `gradio_client`, Chrome headless).
Datos verificados para el texto: `python-rsa` archivado en GitHub desde el 2025-04-16 (la guía remite a cryptography);
docs de W&B redirigen a CoreWeave. 761 tests, ruff limpio en `src`/`tests`, 6 de 7 mutaciones en rojo con el árbol
restaurado; CSP limpia en Chrome (2 fichas × claro/oscuro, control positivo con 2 violaciones). Sin cambios de
categorías ni librerías: no hizo falta `freeze` ni `catalog starts`.

### 2026-12-10 (2) — Ronda 3 mergeada (PR #24); permisos; diseño de 8c
El usuario mergeó el PR #24 y pidió no aprobar cada comando: permisos en `.claude/settings.local.json` (ignorado por
git) con `uv run`, `curl`, `python3`, git de lectura y utilidades permitidos, y `git add/commit/push/reset/rebase/
merge/stash/tag`, `gh`, el launcher de `impeccable` y `.env` denegados. Producción todavía sin PR #23/#24 (la corrida
del día no había arrancado). 8c: evidencia (docs y términos de PyPI; RSS 5,3 MB contra Index API 249 MB; 211 versiones
en 7 días; ClickPy incompleto), `grill-me` con 10 decisiones, diseño escrito, `design-reviewer` REVISE → incorporado.
README y ROADMAP actualizados (ronda 3 en Shipped, 8c en diseño).

### 2026-12-10 (3) — Etapa 8c implementada (sin commit)
El usuario aprobó el diseño de 8c y pidió que, de acá en adelante, cada acrónimo lleve su significado entre comillas
(guardado en la memoria). TDD por capas: adaptador (42 tests de PyPI), reglas puras (38, con Hypothesis), store, ingesta
(25), CLI, workflow, catálogo, vista, sitio. Lista CalVer armada con un script sobre los 500 feeds reales y revisada a
mano (14). Corrida real sobre una copia de `data/`: 717 pedidos en 46 s, sin fallas; la segunda no escribió nada; el
build dio 160 versiones en la ventana. Chrome: `/es/releases/`, portada y dos fichas en 1280/390 px, claro y oscuro,
sin violaciones ni desborde. Mutaciones: 26 de 26 en rojo; la de `DOCTYPE` sobrevivió primero y se reforzó el test.

### 2026-12-11 — 8c mergeada (PR #25); permisos; producción
El usuario mergeó el PR #25 y pidió no confirmar comandos salvo los destructivos: `.claude/settings.local.json` permite
todo Bash y pregunta por `rm`, `rmdir`, `mv`, `git clean`, `git branch -d/-D`, `git switch/checkout/restore`, `kill`,
`sudo`, `chmod`, `chown` y similares; siguen denegados `git add/commit/push/reset/rebase/merge/tag/stash`, `gh`, el
launcher de `impeccable` y `.env`. Producción: PR #23 y #24 publicados; 8c todavía no (404 en `/es/releases/`).
Comandos para borrar las ramas mergeadas dados al usuario. Prompt de la próxima sesión en `build/proximo-prompt.md`.

### 2026-12-11 (2) — Ronda 4 de guías, buscador y descripciones (sin commit)
Corrida diaria del 2026-12-11 sin arrancar a las 20:54 UTC: 8c sigue sin verificar. Ronda 4 con TDD: `FOURTH_ROUND`
(39 categorías + typing-extensions, porque imaging ya estaba completa) y `ORIGINAL_GUIDES`. 40 guías redactadas, 40
ejemplos corridos aislados con `-W error` (arneses: moto, pgserver, dbt-duckdb, Qt offscreen, Panda3D offscreen, pines
simulados de gpiozero, modelo falso para langchain, conexión falsa para Databricks, API verificada para SageMaker).
El usuario pidió sumar al commit un feedback externo (meta description de `/python/`, sin buscador en `/library/`):
resuelto con TDD (2 tests nuevos) y `modern-web-guidance` (`<search>`, label visible, `spellcheck="false"`). Permisos:
scratchpad como directorio adicional para no pedir confirmación.

### 2026-12-12 (2) — PR #27 mergeado; 8c verificada en producción
El usuario mergeó el PR #27. La corrida diaria del 2026-12-11 (22:08 UTC) publicó 8c: registro de releases ok,
17.859 filas `backfill`, `/es/releases/`, bloque de la portada y "Última versión" en pip. Descubrir ok. El buscador y
las descripciones nuevas ya están en producción.

### 2026-12-17 — Guías, ronda 5; Descubrir semanal con movimiento; animaciones (sin commit)
`git pull` sin cambios; búsqueda de Descubrir del 2026-12-18 todavía no corrió. Ranking recalculado: 36 categorías y,
para las 4 vacantes, el usuario eligió las siguientes de todo el catálogo. TDD: `FIFTH_ROUND` en rojo, después las 40
guías; 39 ejemplos corridos aislados (`-W error`; amqp contra las firmas de su API) y 40 links con 200. El usuario pidió además una semana en Descubrir:
aclaró que es el mismo ranking por estrellas, renovado cada 7 días, con flechas como en un ranking musical, y la
portada como tabla con estrellas; todo en un solo PR. Movimiento calculado de `discover_stars` (ya había dos búsquedas:
2026-12-04 y 2026-12-11). Animaciones: `modern-web-guidance` (transiciones entre documentos, movimiento) e
`impeccable` sin launcher; tres variantes y el usuario eligió la B. Ajustes por revisión visual: flechas SVG en lugar
de glifos, encabezado "Tendencia" oculto a la vista en la portada, sparklines animados solo en la portada (en
`/library/` eran 1000 animaciones a la vez).

### 2026-12-21 — PR #28 verificado en producción
El usuario mergeó el PR #28 (`b96c6e9`); la corrida diaria del 2026-12-18 lo publicó (`site.css?v=aa6f28d58904`, igual
a `main`, con `eco-deposit` y `@view-transition`). `/es/discover/`: 50 filas con movimiento (40 suben, 9 nuevas, 1 se
mantiene, 0 bajan) y la nota "Comparado con la búsqueda del…". Portada: tabla `discover-top` con estrellas y flechas.
`/es/library/six/`: "Para qué sirve". Búsqueda del 2026-12-18: `status: ok`, 200 candidatos, 50 elegidos. Que nadie
baje es coherente: los 9 que salieron ocupaban los puestos 2, 5, 6, 8, 11, 16, 20, 30 y 40 (pasaron los 90 días de
`WINDOW_DAYS`), así que el resto subió.

### 2026-12-21 (2) — Guías, ronda 6 (sin commit)
Rama `guias-ronda-6` (el usuario la crea con el commit). Ranking con el tope de 10 por categoría: cli, serialization,
web y foundations ya llegaban, así que quedaron 24 categorías y 16 vacantes, no 28 y 12 como decía el handoff; el
usuario eligió las siguientes del catálogo (16 de foundations). Ranking: DuckDB sobre las descargas de 2026, la
captura más reciente por (paquete, día), suma por proyecto, primera sin guía por categoría con menos de 10. TDD:
`SIXTH_ROUND` en rojo y después las 40 guías. 35 ejemplos corridos aislados con `-W error` (python 3.12); pymysql,
pika, google-auth, requests-oauthlib y cupy revisados contra su API (sin servidor, credenciales ni GPU). graphviz:
el código DOT se generó bien y `render` falla solo por no tener `dot` en esta máquina. Las 34 dependencias que citan
los textos, verificadas en `requires_dist` de PyPI (pandas pide tzdata solo en Windows: el texto lo dice). 40 enlaces con
200. 931 tests, ruff limpio en `src` y `tests`, 2 de 2 mutaciones en rojo con el árbol restaurado. Sin cambios de
plantillas ni CSS, así que no se repitió la revisión en Chrome.

### 2026-12-21 (3) — PR #29 mergeado; guías, ronda 7 (sin commit)
El usuario mergeó el PR #29 (`7ed92b0`, CI ok); producción todavía sin la corrida posterior. Ronda 7 en
`guias-ronda-7`, mismo criterio (el usuario lo confirmó): 18 categorías por debajo de 10 y 22 vacantes de foundations.
TDD: `SEVENTH_ROUND` en rojo y después las 40 guías. 39 ejemplos corridos aislados con `-W error` (awscli contra
S3 simulado con moto, feast con un repo local y SQLite, keyring con un backend de archivo); opensearch-py, sin servidor,
contra su API. Dependencias citadas verificadas en `requires_dist` de PyPI (pytz: snowflake-connector-python y
flask-babel; importlib-metadata y tomli, solo en Python viejo). 40 enlaces con 200. 932 tests, ruff limpio en `src` y
`tests`, 2 de 2 mutaciones en rojo con el árbol restaurado. Sin cambios de plantillas ni CSS.

### 2026-12-23 — PR #30 mergeado; rondas 6 y 7 verificadas en producción
`/es/library/h11/`, `/tokenizers/`, `/ruff/` y `/regex/` muestran "Para qué sirve". El commit `35611ae` coincide con
`build/guias-ronda-7-commit.txt`, pero la descripción del PR #30 quedó con el texto de `build/guias-tanda-1-pr.md`
(PR #18); el usuario la corrigió el mismo día y ya coincide con `build/guias-ronda-7-pr.md`.

### 2026-12-23 — Buscador de librerías y auditoría del catálogo
Rama `buscador-y-catalogo`. Buscador: combobox con TDD (`tests/test_finder_js.py` corre `rank` con node;
`tests/test_site_browse.py`), Enter seguro con IME, anuncios con 400 ms de espera y opciones con `textContent`.
Auditoría: top 1400 de 2025 y 2026 en ClickPy; 984 fuera del catálogo, sin stubs ni SDK por servicio quedan 183.
presidio-analyzer (64 M, puesto 1883), presidio-anonymizer (43 M, 2321) y scrubadub (18 M, 3563, sin versiones
desde 2023-09) no estaban porque no llegan al top 100 de ningún año ni a la lista curada; entran a mano. El repo
de presidio es `data-privacy-stack/presidio` (microsoft/presidio redirige) y el de pandera `unionai-oss/pandera`.
Estrellas: 916 de ~1000 consultas por hora ya en uso; con 533 repos no entra en una corrida, así que pasan a dos
mitades con `star_part` (hash SHA-256 del nombre en minúsculas, valores fijados por test).

### 2026-12-23 — PR #31 mergeado; `build/` limpiado
Commit `835507e` y descripción del PR iguales a `build/buscador-y-catalogo-*` (salvo saltos de línea finales).
Merge `a40878c`, CI `test` ok; producción todavía sin la corrida diaria. Se borró todo `build/` (textos de PR
ya mergeados, vistas previas, `site/`, salidas de spikes, ~480 MB) salvo `auditoria-catalogo.md`.

### 2026-12-23 (3) — Guías, ronda 8 (sin commit)
Rama `guias-ronda-8`. Ranking recalculado con el catálogo de 577 (DuckDB sobre las descargas de 2026, captura más
reciente por paquete y día): 20 categorías con pendientes por debajo de 10 y 20 vacantes. Criterio de vacantes,
hecho explícito en esta ronda: las siguientes de todo el catálogo, sin pasar de 10 por categoría salvo foundations
(en las rondas 6 y 7 salieron todas de foundations por volumen); web ya tenía 12. TDD: `EIGHTH_ROUND` en rojo y
después las 40 guías. 37 ejemplos corridos aislados con `-W error` (python 3.12): anthropic contra un servidor
falso local, websocket-client contra un eco local, playwright con Chrome del sistema, pypdfium2 con un PDF de
reportlab, asn1crypto con un certificado de cryptography; google-cloud-storage, kafka-python y faster-whisper
revisados contra su API (sin credenciales, broker ni modelo). Dependencias citadas verificadas en `requires_dist` de
PyPI; chardet y toml no tienen dependientes grandes y van como librerías de uso directo. 40 enlaces con 200. 944
tests, ruff limpio, 2 de 2 mutaciones en rojo con el árbol restaurado. Sin cambios de plantillas ni CSS.

### 2026-12-29 — PR #32 en producción; tooltip del comparador
Verificado: CI `test` en verde en `0925c96`; `/es/library/` con el buscador, `/es/library/presidio-analyzer/`,
`/anthropic/` y `/webencodings/` con 200 en https://ecopy.pages.dev. Discover del 25: ok, 200 candidatos, 50
elegidos. Bug reportado por el usuario: el tooltip de `/compare/` mostraba «pip0,583%». Causa: el marcado por defecto
de ECharts separa nombre y valor con `style="float:right;margin-left:20px"`, y la CSP `style-src 'self'` lo bloquea
(Chrome registró 14 violaciones al pasar el mouse; también se perdía el punto de color). Arreglo: `formatter` propio
en `compare.js` con clases (`.tip-row`, `.tip-value`, `.swatch .slot-N`) en `site.css`, textos por
`echarts.format.encodeHTML`. Verificado con Playwright y Chrome contra `ecopy serve`: «pip 0,58%» y «uv 0,09%»
separados, 0 violaciones de CSP. Los tooltips de `charts.js` ya usaban su propio formatter y no tienen el problema.

### 2026-12-29 (2) — Guías, ronda 9 (sin commit)
Rama `guias-ronda-9` desde `9af724c`. Ranking con el mismo criterio de la ronda 8 (DuckDB sobre las descargas de
2026): 11 categorías con pendientes por debajo de 10 y 29 vacantes, 21 de foundations. TDD: `NINTH_ROUND` en rojo y
después las guías; el test suma que toda categoría por debajo de 10 ya no tenga librerías sin guía. Once vacantes son
backports (nueve de Python 2: argparse, enum34, ipaddress, typing, funcsigs, futures, backports-abc,
backports-ssl-match-hostname y functools32; más singledispatch e importlib-resources, que siguen activos). Las nueve
de Python 2, como la guía de six, dicen que el código nuevo no las necesita y su ejemplo usa el módulo estándar. Datos verificados en PyPI y
en los README: bleach sin versiones desde la 6.4.0 (2026-06-05, issue 698), appdirs obsoleta (platformdirs), py y
entrypoints en modo mantenimiento, atomicwrites sin mantenimiento, future innecesaria según sus autores, futures y
typing con `requires_python` que pip no instala en Python 3 / 3.5+. Dependientes en `requires_dist`: toolz ← dask y
partd; zope-interface ← twisted, pyramid y scrapy; py ← retry; pbr ← oslo-config y python-novaclient; appdirs ← fs y
pyppeteer; entrypoints ← papermill. 38 ejemplos corridos aislados con `-W error` (python 3.12); openai-whisper y pbr
revisados contra su código y su documentación. 40 enlaces con 200. 945 tests, ruff limpio en `src tests`, 2 de 2
mutaciones en rojo con el árbol restaurado. Sin cambios de plantillas ni CSS.
