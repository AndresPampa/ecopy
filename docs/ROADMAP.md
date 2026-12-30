# Roadmap — ecopy

> Mapa del proyecto por etapas. Estado entre sesiones → `docs/HANDOFF.md`; qué construir →
> `docs/prd.md`. Solo la etapa en curso se detalla; las demás son una línea.
>
> **Flujo (proyecto de una persona):** cada etapa = una rama `etapa-N-<tema>` → commit(s) → PR
> a `main`. Sin issues ni OpenSpec. Un slice se tilda cuando su resultado está en la rama
> (verificado); la etapa se colapsa en *Shipped* al mergear.

## Etapas

- ✅ **Etapa 0 — Spikes de validación:** las incógnitas que condicionan el PRD quedan respondidas
  con evidencia y una decisión escrita.
- ✅ **Etapa 1 — Tracer bullet (local):** un paquete, de ClickPy a una página generada y servida
  en local, atravesando `sources → store → metrics → site → cli`. Sin Actions ni Cloudflare.
  Las Etapas 2–4 también se prueban en local.
- ✅ **Etapa 2 — Datos completos:** (incluye cerrar la taxonomía de categorías y tags en el YAML) backfill desde 2016-01-22 (vistas desde 2017), catálogo ~500 (YAML + top 100 anual,
  renombres), procedencia por fila, ingesta diaria y validación con "Actualización fallida".
- ✅ **Etapa 3 — Vista anual:** cuota por categoría, movers, recién llegados, adopción de versiones,
  línea de tiempo, volumen total con advertencia, YTD y rankings congelados.
- ✅ **Etapa 4 — Base visual, librerías y comparador:** cabecera, navegación, portada y sistema de
  estilos (`impeccable` + `dataviz`); fichas con series y sparklines, comparador, releases de
  Python, estrellas, páginas de dominio/categoría y filtro por tags.
- ✅ **Ajustes visuales de la Etapa 4:** selector de tema, créditos, alineación y comparador vacío.
- ✅ **Etapa 5 — Publicación del MVP:** EN/ES completo, metodología, CSP/`_headers`, accesibilidad,
  GitHub Actions (cron diario) y despliegue en https://ecopy.pages.dev.
- [ ] **Usuario, desde el 2027-01-08:** cierre de 2026 (`catalog refresh` → revisar diff → `freeze` → commit).
- 📋 **Guías, cobertura** (plan acordado el 2026-12-02): rondas de una guía por categoría hasta tener las 10 más
  descargadas de cada categoría (unas 260 más); seguir hasta cubrir el 80 % del catálogo (400 de 500). Las de soporte
  dicen que lo son y qué librería las usa. El 20 % restante se decide a criterio al llegar al 80 %.
- **Orden acordado (2026-12-04):** 1) ~~links externos~~ (PR #23) → 2) ~~guías, ronda 3~~ (PR #24) → 3) ~~Etapa 8c~~ (diseño e implementación, 2026-12-10).
- ✅ **Etapa 8c — Releases recientes del catálogo** (PR #25, 2026-12-10; en producción desde la corrida del 2026-12-11):
  versiones estables de los últimos 7 días de las 500 librerías, desde el RSS por proyecto de PyPI, a diario dentro
  de `ingest`. Página `/releases/`, bloque en la portada y "Última versión" en la ficha. Diseño: sección 8c de
  `docs/design/etapa-8-fuente-de-informacion.md`.
- 📋 **Guías hacia el 80 %:** 462 de 577 (faltan 81 tras la ronda 9). Primera fase cumplida: toda categoría tiene 10
  guías o ya no le quedan librerías sin guía. Falta definir el criterio para pasar de 10 por categoría.
- [ ] **Octubre de 2027:** revisar si endoflife.date pasa a mandar sobre `python_releases.yaml`.
- 📋 **Después del MVP:** Trending y Seguridad (Fase 3); cuentas y encuestas (Fase 4).

## Shipped

- ✅ **Guías, ronda 9** (2026-12-29, falta el PR): 40 guías (381 en total), una por cada una de las 11 categorías
  por debajo de 10 guías más 29 vacantes (21 de foundations y 8 de categorías con lugar). Nueve son backports de
  Python 2 (argparse, enum34, typing, futures, functools32…) y sus guías muestran el módulo estándar; bleach se marca
  sin mantenimiento desde la 6.4.0 (junio de 2026), y appdirs, py, entrypoints, atomicwrites y future como obsoletas.
- ✅ **Guías, ronda 8** (PR #32, 2026-12-23): 40 guías (341 en total), una por cada una de las 20 categorías
  por debajo de 10 guías más 20 vacantes con las siguientes de todo el catálogo (13 de foundations y 7 de categorías
  con lugar: dev-tools, http-clients, cloud-devops, security y llm). Datos que cambian el texto: nest-asyncio sin
  versiones desde 2024, toml desde 2020 y asn1crypto desde 2022; async-timeout reemplazada por asyncio.timeout.
- ✅ **Buscador de librerías + auditoría del catálogo** (PR #31, 2026-12-23): combobox arriba de `/library/`
  que sugiere al escribir y abre la ficha. Auditoría con ClickPy (`build/auditoria-catalogo.md`): 183 candidatas
  fuera del catálogo; entran 77 elegidas (presidio-analyzer, presidio-anonymizer y scrubadub incluidas), 577 en
  total. Las estrellas pasan a dos corridas por semana (lunes y jueves, una mitad de los repos cada una).
- ✅ **Guías, ronda 7** (PR #30, 2026-12-21): 40 guías (301 en total), una por cada una de las 18 categorías
  por debajo de 10 guías más 22 vacantes con las siguientes de todo el catálogo (todas de foundations). Datos que
  cambian el texto: Material for MkDocs con arreglos críticos hasta mayo de 2027 (sucesor: Zensical), backoff sin
  versiones desde 2022, awscli 1 en PyPI (AWS recomienda la 2), lightgbm 4.7 con `eval_X`.
- ✅ **Guías, ronda 6** (PR #29, 2026-12-21): 40 guías (261 en total), una por cada una de las 24 categorías
  por debajo de 10 guías más 16 vacantes con las siguientes de todo el catálogo (todas de foundations, de soporte, con
  quién depende de ellas verificado en PyPI). tokenizers usa la API de la 1.0 (2026-12-15) y lo aclara.
- ✅ **Guías, ronda 5 + Descubrir semanal + animaciones** (PR #28, 2026-12-18): 40 guías (221 en total), una
  por cada una de las 36 categorías con librerías libres más 4 vacantes con las siguientes de todo el catálogo
  (charset-normalizer, cffi, six, pycparser); las de soporte lo dicen y nombran a quien las usa. Descubrir: flecha
  verde, roja o amarilla (o "nuevo") contra la búsqueda semanal anterior, calculada de `discover_stars` sin datos
  nuevos; la portada pasa a tabla con estrellas. Animaciones solo en CSS, variante B elegida por el usuario.
- ✅ **Guías, ronda 4 + buscador y descripciones** (PR #27, 2026-12-12): 40 guías (181 en total), una por cada
  categoría con librerías sin guía (39; imaging ya estaba completa) más typing-extensions; las 6 de soporte lo dicen y
  nombran a quien las usa. Por feedback externo: buscador por nombre en `/library/` (junto a los tags, con enlace
  arriba) y descripción propia en `/python/`, `/library/`, `/compare/`, dominios y categorías.
- ✅ **Guías, ronda 3** (PR #24, 2026-12-10): la siguiente librería sin guía de cada una de las 40 categorías (141 en
  total); las 7 de soporte dicen que lo son y qué librería las usa.
- ✅ **Links externos en pestaña nueva** (PR #23, 2026-12-09): `target="_blank"`, `rel` con `noopener noreferrer` y aviso
  oculto para lectores de pantalla en EN/ES; test sobre plantillas y sitio armado.
- ✅ **Etapa 8b — Descubrir repos** (PR #21, 2026-12-04): búsqueda semanal de GitHub (Python, creados en 90 días, por
  estrellas), `/discover/` EN/ES con 50 repos, bloque en la portada y pedidos de retiro por la plantilla
  `.github/ISSUE_TEMPLATE/retiro.yml`. Primera búsqueda real el 2026-12-04: 200 candidatos, 50 elegidos. Sin curaduría
  por contenido. Diseño en `docs/design/etapa-8-fuente-de-informacion.md`.
- ✅ **Guías, ronda 2** (PR #19, 2026-12-03): la primera librería sin guía de cada una de las 40 categorías (101 en
  total); las de soporte dicen que lo son y qué librería las usa.
- ✅ **Guías, tanda 1 y resaltado** (PR #18, 2026-12-02): 30 guías de librerías de uso directo (61 en total) y
  ejemplos con sintaxis resaltada en el build (Pygments → tokens con clase, colores en `site.css`, variante C; sin JS
  y sin cambios en la CSP).
- ✅ **Guías de librerías** (PR #17, 2026-12-01): sección "Para qué sirve" en la ficha (para qué se usa, qué resuelve,
  por qué conviene, ejemplo mínimo y documentación oficial), 31 guías en `catalog/library_guides.yaml` validadas por
  `Catalog.load`.

- ✅ **Etapa 8a — `/python/` como fuente de información** (PR #16, 2026-12-01): destacados curados 3.10–3.15 con su
  fuente, PEPs y ciclos de endoflife.date en la ingesta diaria (`ingest --only reference`), fase y último parche,
  versión en desarrollo, "Datos hasta" en la portada. Diseño en `docs/design/etapa-8-fuente-de-informacion.md`.

- ✅ **Caída del 2026-08-25 explicada** (PR #15, 2026-11-26): era el cambio de conteo de PyPI (deja de contar los
  `.metadata`); metodología con la causa y † en las cuotas de 2026, en los movers de 2027 y en la portada.
- ✅ **Estáticos con versión** (PR #14, 2026-11-15): cada URL de `/static/` lleva `?v=` con el hash de su
  contenido y `ecopy serve` manda `Cache-Control: no-cache` (el logo deformado que se vio con `serve`).
- ✅ **Etapa 7 — Categorías en Libraries y cierre anual** (PR #13, 2026-11-12): bloques por dominio con
  todas las categorías y ranking plegado de las 40 en `/library/`, cuota en "Explore by domain", cierre
  provisional de un año sin congelar y `catalog refresh` que vuelve a pedir los años sin congelar.
- ✅ **Etapa 6 — Logo, rankings y datos de las fichas** (PR #12, 2026-11-12): marca eco-py con la serpiente
  como guion, listas de mayor a menor, series desde la primera versión vigente en PyPI
  (`catalog/series_start.yaml`) y porcentajes con 3 decimales.
- ✅ **Etapa 5 — Publicación del MVP** (PR #9, 2026-11-10): sitio en https://ecopy.pages.dev con
  actualización diaria por GitHub Actions; entrada y SEO, metodología, accesibilidad a 320/390 px,
  auditoría de seguridad y sus arreglos. `python_minor` codificado quedó para después: ClickPy no tiene
  separadores en ese campo (0 filas) y codificarlo cambiaría claves ya guardadas.
- ✅ **Ajustes visuales de la Etapa 4** (PR #8, 2026-11-10): selector de tema Pythonista/Pythoneer,
  créditos en el pie, cabecera alineada y comparador vacío sin eje suelto.
- ✅ **Etapa 4 — Base visual, librerías y comparador local** (PR #6 y #7, 2026-11-10): dirección
  Estratos, fichas ampliadas, listados con sparklines y filtro por tags, dominios y categorías,
  comparador, releases de Python y estrellas de 458 repos con `ecopy stars`. Diseño en
  `docs/design/etapa-4-librerias-y-comparador.md`.
- ✅ **Etapa 3 — Vista anual local** (PR #5, 2026-11-09): páginas por año EN/ES con cuotas, movers,
  recién llegados, adopción de Python, línea de tiempo y volumen; años cerrados congelados con
  `ecopy freeze`. Diseño en `docs/design/etapa-3-vista-anual.md`.
- ✅ **Etapa 2 — Datos completos local** (PR #4, 2026-11-09): catálogo de 500, backfill desde 2016,
  totales de PyPI, versiones de Python, ingesta con reobservación, validación y aviso de fallo.
  Diseño en `docs/design/etapa-2-datos-completos.md`.
- ✅ **Etapa 1 — Tracer bullet local** (PR #3, 2026-11-09): `ingest → build → serve` de punta a
  punta con `fastapi`; ficha EN/ES con ECharts y CSP estricta. Diseño en
  `docs/design/etapa-1-tracer-bullet.md`.
- ✅ **Etapa 0 — Spikes de validación** (PR #2, 2026-11-07): S1–S5 con informe, script
  reproducible y decisión confirmada en `docs/spikes/`; PRD actualizado. S6 pasó a la Etapa 5.
