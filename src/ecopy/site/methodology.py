"""Textos de la página de metodología. Las fechas y la versión vienen del código, no de acá."""

from __future__ import annotations

from datetime import date

DISCONTINUITY_NOTES = {
    "en": {
        date(2018, 7, 27): "Total volume triples and never returns to its previous level.",
        date(2026, 8, 24): (
            "PyPI stops counting the .metadata files (PEP 658) and other files that are not "
            "distributions, which installers fetch while resolving; only .whl, .tar.gz and .zip "
            "files count from now on. The change is not retroactive and this day already mixes "
            "both counts. Total volume falls by about a third, but not evenly: packages that "
            "release often lose the most and packages that only publish source archives lose "
            "nothing. Shares before and after this date are therefore not fully comparable: in "
            "the four weeks after it, net of the same weeks of 2025, Data & AI lost 1.2 share "
            "points. ClickPy counts those files as wheels, so earlier data cannot be corrected."
        ),
    },
    "es": {
        date(2018, 7, 27): "El volumen total se triplica y no vuelve a su nivel anterior.",
        date(2026, 8, 24): (
            "PyPI deja de contar los archivos .metadata (PEP 658) y otros que no son "
            "distribuciones, que los instaladores piden al resolver dependencias; desde entonces "
            "solo cuentan los .whl, .tar.gz y .zip. El cambio no es retroactivo y este día ya "
            "mezcla las dos cuentas. El volumen total cae cerca de un tercio, pero no parejo: los "
            "paquetes que publican versiones seguido pierden más y los que solo publican código "
            "fuente no pierden nada. Por eso las cuotas de antes y de después de esta fecha no son "
            "del todo comparables: en las cuatro semanas siguientes, descontado lo que pasó en las "
            "mismas semanas de 2025, Datos e IA perdió 1,2 puntos de cuota. ClickPy cuenta esos "
            "archivos como wheels, así que los datos anteriores no se pueden corregir."
        ),
    },
}

DISCONTINUITY_SOURCES = {
    date(2026, 8, 24): "https://blog.pypi.org/posts/2026-08-31-download-counts/",
}

TEXTS = {
    "en": {
        "lead": (
            "Where every figure on eco-py comes from, how it is calculated and what it cannot tell "
            "you."
        ),
        "version": "Current methodology version: {version}.",
        "sections": (
            (
                "Sources",
                (
                    "Downloads come from ClickPy, a public ClickHouse service that aggregates the "
                    "PyPI download logs. Data starts on {start} and is read once a day, up to the "
                    "previous day in UTC.",
                    "GitHub stars come from each repository's star history, counted per week. "
                    "Python release and end-of-support dates are kept in the catalog from "
                    "endoflife.date and python.org.",
                    "The Python page also reads, once a day, the PEP index at peps.python.org "
                    "(public domain or CC0: number, title, status and versions; never authors) and "
                    "endoflife.date (latest patch and end of bug fixes). If endoflife.date "
                    "disagrees with the catalog, the catalog wins and the update flags it for "
                    "review. If either source fails, the page keeps the last good copy and says "
                    "when it was read.",
                ),
            ),
            (
                "What a download is",
                (
                    "A download is a file fetched from PyPI: continuous integration, mirrors and "
                    "bots count the same as a person. Downloads are not users, and total volume "
                    "grows for reasons unrelated to popularity.",
                    "That is why eco-py compares shares instead of raw counts. A library's share "
                    "is "
                    "its downloads in a month divided by all PyPI downloads that month. The share "
                    "of a category or domain is its downloads divided by those of the whole "
                    "catalog in the same period.",
                ),
            ),
            (
                "The catalog",
                (
                    "About 500 packages: the union of the top 100 of every year since 2017 plus a "
                    "curated list per category. Libraries that were at the top in past years stay "
                    "in the catalog after they fall, so rankings do not show only today's "
                    "survivors.",
                    "Each library has one main category; tags are only for browsing. Renamed "
                    "packages are linked, never added together.",
                    "Some library pages explain what the library is for, what it solves and why it "
                    "helps, with a minimal code example. These guides are written by eco-py as a "
                    "starting point and link to the official documentation; they do not rank or "
                    "recommend anything.",
                    "A name on PyPI can carry downloads from before the library existed: releases "
                    "deleted later, or a name another project used first. When a name had fewer "
                    "than 100 downloads per day before its first release still on PyPI, its series "
                    "starts at that release and the page says how many downloads were left out. "
                    "With more than that, the earlier downloads are kept as real history. Yearly "
                    "shares by category still count them.",
                ),
            ),
            (
                "Years and rankings",
                (
                    "Years are calendar years in UTC. A year in progress is compared with the same "
                    "dates of the previous year, never with a complete year.",
                    "Movers rank the change in share of the catalog, in percentage points, against "
                    "the previous year. Foundations (packages installed as dependencies of almost "
                    "everything) are left out of movers and newcomers so they do not crowd the "
                    "list.",
                    "Closed years are frozen together with the methodology version that produced "
                    "them. A new version recalculates them; it never edits a frozen year by hand.",
                    "A year that has just closed is shown as a provisional close until it is "
                    "frozen: its figures are recalculated with every update and may still change.",
                ),
            ),
            (
                "Python versions",
                (
                    "Version adoption uses closed months only. Shares are calculated over real "
                    "CPython versions; downloads without a version and values that are not a "
                    "version are shown apart.",
                    "The highlights of each version are written by eco-py from its What's New and "
                    "link to their source: a PEP or a section of that page. Every PEP a highlight "
                    "cites is checked against the PEP index. The next version is shown as in "
                    "development, with only its accepted PEPs.",
                ),
            ),
            (
                "GitHub stars",
                (
                    "Star history is net: it only counts people who still have the star, dated "
                    "when they gave it. Old repositories can show a jump in their first week. "
                    "eco-py stores counts only, never who starred.",
                ),
            ),
            (
                "Discover",
                (
                    "The Discover page lists GitHub repositories with Python as their main "
                    "language, created in the last 90 days and ordered by stars. It reads the "
                    "GitHub search API once a week. For each repository shown it keeps only its "
                    "numeric ID, name, description, creation date, license, topics and stars; "
                    "never data about its owner or about the people who starred it.",
                    "Filters: at least 50 stars and 14 days old; no forks, archived or disabled "
                    "repositories, templates or mirrors; at most 2 repositories per owner. The "
                    "list is automatic, not a recommendation: stars can be bought and a "
                    "repository can be malicious. If the search fails, the previous list stays; "
                    "after 10 days without a good search the page says so and the home page hides "
                    "it.",
                    "Weekly moves: each repository is compared with its place in the previous "
                    "weekly search, like a music chart. A green arrow means it went up, a red "
                    "one that it went down and a yellow one that it kept its place; new means it "
                    "was not in that list. Excluded repositories leave both lists.",
                    "Removal requests: open an issue at github.com/AndresPampa/ecopy with the "
                    "Removal request template. The repository leaves the site and the current "
                    "list with the next update; earlier versions stay in the history of the data "
                    "repository.",
                ),
            ),
            (
                "Recent releases",
                (
                    "The Recent releases page lists the stable versions that the catalog "
                    "libraries published on PyPI in the last 7 days. Every day eco-py reads the "
                    "RSS feed of each library (its latest 40 versions) and, for the versions of "
                    "those 7 days, the PyPI JSON API to know whether they were yanked or deleted. "
                    "It keeps only the version, its upload date and that status; never the "
                    "author or their email, which the feed also carries.",
                    "Left out: pre-releases (alpha, beta, release candidates and development "
                    "versions; the library page shows the latest one if it is newer than the "
                    "latest stable), yanked versions and deleted versions. A version yanked or "
                    "deleted after its 7 days is not detected, so a library page may still show "
                    "it as its latest version.",
                    "The kind of change compares each version with the highest earlier stable "
                    "one: major if the first number changes, minor if the second does, patch "
                    "otherwise. Libraries that number versions by date (the first number is a "
                    'year, or the catalog marks them) say "by date". Without a known earlier '
                    'stable version, or with a version outside PEP 440, the kind is "—". If '
                    "there is no good update for more than 3 days, the page says so and the home "
                    "page hides the block.",
                ),
            ),
            (
                "Updates and corrections",
                (
                    "Data is updated every day and validated before publishing. If validation "
                    "fails, the site keeps the last good data and says so at the top of every "
                    "page.",
                    "Corrections from the source are stored as new files; nothing is overwritten. "
                    "All data and code are public in the repository.",
                ),
            ),
        ),
        "calendar_heading": "Known data problems",
        "calendar_text": (
            "These periods apply to every package. A month without data is a break in the line, "
            "not a zero, and the month in progress is a band with its partial value, never a "
            "projection."
        ),
        "gaps": "Gaps in the source",
        "degraded": (
            "Degraded days: below half of the median of the same weekday in the four previous weeks"
        ),
        "discontinuities": "Discontinuities",
        "source": "source: PyPI blog",
        "discontinuities_text": (
            "Changes in the level of total volume. Growth is not calculated across them, and no "
            "cause is attributed without evidence."
        ),
    },
    "es": {
        "lead": ("De dónde sale cada cifra de eco-py, cómo se calcula y qué no puede decirte."),
        "version": "Versión metodológica vigente: {version}.",
        "sections": (
            (
                "Fuentes",
                (
                    "Las descargas vienen de ClickPy, un servicio público de ClickHouse que agrega "
                    "los registros de descargas de PyPI. Los datos empiezan el {start} y se leen "
                    "una vez por día, hasta el día anterior en UTC.",
                    "Las estrellas de GitHub vienen de la historia de estrellas de cada "
                    "repositorio, contada por semana. Las fechas de lanzamiento y fin de soporte "
                    "de Python se guardan en el catálogo a partir de endoflife.date y python.org.",
                    "La página de Python además lee una vez por día el índice de PEPs de "
                    "peps.python.org (dominio público o CC0: número, título, estado y versiones; "
                    "nunca autores) y endoflife.date (último parche y fin de correcciones). Si "
                    "endoflife.date no coincide con el catálogo, manda el catálogo y la "
                    "actualización lo avisa para revisarlo. Si alguna fuente falla, la página "
                    "conserva la última copia buena y dice cuándo se leyó.",
                ),
            ),
            (
                "Qué es una descarga",
                (
                    "Una descarga es un archivo bajado de PyPI: la integración continua, los "
                    "espejos y los bots cuentan igual que una persona. Las descargas no son "
                    "usuarios, y el volumen total crece por razones ajenas a la popularidad.",
                    "Por eso eco-py compara cuotas y no conteos. La cuota de una librería son sus "
                    "descargas de un mes divididas por todas las descargas de PyPI de ese mes. La "
                    "cuota de una categoría o dominio son sus descargas divididas por las de todo "
                    "el catálogo en el mismo período.",
                ),
            ),
            (
                "El catálogo",
                (
                    "Unos 500 paquetes: la unión del top 100 de cada año desde 2017 más una lista "
                    "curada por categoría. Las librerías que estuvieron arriba en años pasados "
                    "siguen en el catálogo aunque caigan, para que los rankings no muestren solo "
                    "a las sobrevivientes de hoy.",
                    "Cada librería tiene una categoría principal; los tags son solo para navegar. "
                    "Los paquetes renombrados se enlazan, nunca se suman.",
                    "Algunas fichas explican para qué sirve la librería, qué resuelve y por qué "
                    "conviene, con un ejemplo mínimo de código. Esas guías las redacta eco-py como "
                    "punto de partida y enlazan a la documentación oficial; no ordenan ni "
                    "recomiendan nada.",
                    "Un nombre de PyPI puede traer descargas de antes de que la librería "
                    "existiera: versiones borradas después, o un nombre que antes usó otro "
                    "proyecto. Cuando un nombre tuvo menos de 100 descargas por día antes de su "
                    "primera versión que sigue en PyPI, la serie empieza en esa versión y la ficha "
                    "dice cuántas descargas quedaron fuera. Con más que eso, lo anterior se "
                    "conserva como historia real. Las cuotas anuales por categoría las siguen "
                    "contando.",
                ),
            ),
            (
                "Años y rankings",
                (
                    "Los años son calendario en UTC. Un año en curso se compara con las mismas "
                    "fechas del año anterior, nunca con un año completo.",
                    "Los movers ordenan el cambio de cuota del catálogo, en puntos, contra el año "
                    "anterior. La infraestructura base (paquetes que se instalan como dependencia "
                    "de casi todo) queda fuera de movers y recién llegados para no tapar la lista.",
                    "Los años cerrados se congelan junto con la versión metodológica que los "
                    "produjo. Una versión nueva los recalcula; nunca se edita un año congelado a "
                    "mano.",
                    "Un año recién terminado se muestra como cierre provisional hasta que se "
                    "congela: sus cifras se recalculan en cada actualización y todavía pueden "
                    "cambiar.",
                ),
            ),
            (
                "Versiones de Python",
                (
                    "La adopción de versiones usa solo meses cerrados. Las cuotas se calculan "
                    "sobre versiones reales de CPython; las descargas sin versión y los valores "
                    "que no son una versión se muestran aparte.",
                    "Los destacados de cada versión los redacta eco-py a partir de su What's New y "
                    "enlazan a su fuente: un PEP o una sección de esa página. Cada PEP citado se "
                    "verifica contra el índice de PEPs. La versión siguiente se muestra en "
                    "desarrollo, solo con sus PEPs aceptados.",
                ),
            ),
            (
                "Estrellas de GitHub",
                (
                    "La historia de estrellas es neta: solo cuenta a quienes conservan la "
                    "estrella, fechada cuando la dieron. Los repositorios viejos pueden mostrar un "
                    "salto en su primera semana. eco-py guarda solo conteos, nunca quién dio la "
                    "estrella.",
                ),
            ),
            (
                "Descubrir",
                (
                    "La página Descubrir lista repositorios de GitHub con Python como lenguaje "
                    "principal, creados en los últimos 90 días y ordenados por estrellas. Lee la "
                    "API de búsqueda de GitHub una vez por semana. De cada repositorio que muestra "
                    "guarda solo su ID numérico, nombre, descripción, fecha de creación, licencia, "
                    "temas y estrellas; nunca datos de su dueño ni de quienes le dieron estrella.",
                    "Filtros: al menos 50 estrellas y 14 días de antigüedad; sin forks, "
                    "repositorios archivados o deshabilitados, templates ni mirrors; como máximo 2 "
                    "repositorios por dueño. La lista es automática, no una recomendación: las "
                    "estrellas se pueden comprar y un repositorio puede ser malicioso. Si la "
                    "búsqueda falla, queda la lista anterior; con 10 días sin una búsqueda buena, "
                    "la página lo avisa y la portada la oculta.",
                    "Movimiento semanal: cada repositorio se compara con su puesto en la "
                    "búsqueda semanal anterior, como en un ranking musical. Una flecha verde "
                    "indica que subió, una roja que bajó y una amarilla que mantuvo el puesto; "
                    "nuevo indica que no estaba en esa lista. Los repositorios excluidos salen "
                    "de las dos listas.",
                    "Pedidos de retiro: abrí un issue en github.com/AndresPampa/ecopy con la "
                    "plantilla Pedido de retiro. El repositorio sale del sitio y de la lista "
                    "vigente con la actualización siguiente; las versiones anteriores quedan en la "
                    "historia del repositorio de datos.",
                ),
            ),
            (
                "Releases recientes",
                (
                    "La página Releases recientes lista las versiones estables que las librerías "
                    "del catálogo publicaron en PyPI en los últimos 7 días. Todos los días eco-py "
                    "lee el feed RSS de cada librería (sus últimas 40 versiones) y, para las "
                    "versiones de esos 7 días, la API JSON de PyPI para saber si fueron retiradas "
                    "o borradas. Guarda solo la versión, su fecha de subida y ese estado; nunca el "
                    "autor ni su email, que el feed también trae.",
                    "Quedan afuera: las pre-releases (alfa, beta, release candidates y versiones "
                    "de desarrollo; la ficha muestra la última si es más nueva que la última "
                    "estable), las versiones retiradas y las borradas. Una versión retirada o "
                    "borrada después de sus 7 días no se detecta: la ficha puede seguir "
                    "mostrándola como última versión.",
                    "El tipo de cambio compara cada versión con la estable anterior más alta: "
                    "mayor si cambia el primer número, menor si cambia el segundo y parche si no. "
                    "Las librerías que numeran por fecha (el primer número es un año, o el "
                    'catálogo las marca) dicen "por fecha". Sin una estable anterior conocida, '
                    'o con una versión fuera de PEP 440, el tipo es "—". Si pasan más de 3 días '
                    "sin una actualización buena, la página lo avisa y la portada oculta el "
                    "bloque.",
                ),
            ),
            (
                "Actualización y correcciones",
                (
                    "Los datos se actualizan todos los días y se validan antes de publicar. Si la "
                    "validación falla, el sitio conserva los últimos datos buenos y lo avisa "
                    "arriba de cada página.",
                    "Las correcciones de la fuente se guardan como archivos nuevos; nada se "
                    "sobrescribe. Todos los datos y el código son públicos en el repositorio.",
                ),
            ),
        ),
        "calendar_heading": "Problemas conocidos de los datos",
        "calendar_text": (
            "Estos períodos valen para todos los paquetes. Un mes sin datos es un corte en la "
            "línea, no un cero, y el mes en curso es una franja con su valor parcial, nunca una "
            "proyección."
        ),
        "gaps": "Huecos de la fuente",
        "degraded": (
            "Días degradados: por debajo de la mitad de la mediana del mismo día de la semana en "
            "las cuatro semanas anteriores"
        ),
        "discontinuities": "Discontinuidades",
        "source": "fuente: blog de PyPI",
        "discontinuities_text": (
            "Cambios de nivel del volumen total. El crecimiento no se calcula a través de ellos y "
            "no se atribuye causa sin evidencia."
        ),
    },
}
