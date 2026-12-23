"""Textos del sitio en cada idioma y etiquetas de la taxonomía."""

from __future__ import annotations

from collections.abc import Mapping

TEXTS = {
    "en": {
        "switch_label": "Español",
        "first_data": "First day with data",
        "earlier_note": (
            "The series starts on {date}, the first release still on PyPI. Before that the name "
            "had {n} downloads of releases that are no longer on PyPI; they are left out."
        ),
        "last_closed": "Last closed month",
        "yearly_title": "Downloads per year",
        "monthly_title": "Downloads per month",
        "year": "Year",
        "month": "Month",
        "downloads": "Downloads",
        "status": "Status",
        "package_start": "Since first release",
        "source_gap": "Source gaps ({with_data} of {expected} days)",
        "degraded": "Degraded days ({degraded})",
        "ytd": "Year to date",
        "in_progress": "In progress",
        "complete": "Complete",
        "no_data": "No data",
        "chart_alt": "Line chart of downloads per month. The table has the same data.",
        "in_progress_note": (
            "{month} in progress: {downloads} downloads in {days} of {total} days. The line stops "
            "at the last closed month."
        ),
        "discontinuity_mark": "discontinuity",
        "main_nav": "Main",
        "nav_years": "Years",
        "nav_libraries": "Libraries",
        "nav_compare": "Compare",
        "nav_python": "Python",
        "nav_discover": "Discover",
        "discover_title": "New Python repos gaining stars",
        "discover_description": (
            "GitHub repositories with Python as their main language, created in the last 90 days "
            "and ordered by stars."
        ),
        "discover_lead": (
            "GitHub repositories with Python as their main language, created in the last 90 days "
            "and ordered by stars."
        ),
        "discover_criteria": (
            "Search of {date}: at least 50 stars and 14 days old; no forks, archived repositories, "
            "templates or mirrors; at most 2 per owner."
        ),
        "discover_warning": (
            "Automatic list, not a recommendation: review the code before installing anything."
        ),
        "discover_stale": (
            "This list is from {date}: the latest searches failed and it may be out of date."
        ),
        "discover_rank": "#",
        "discover_repo": "Repository",
        "discover_about": "Description",
        "discover_stars": "Stars",
        "discover_age": "Age",
        "days_count": "{n} days",
        "discover_license": "License",
        "discover_topics": "Topics",
        "license_other": "other / unidentified",
        "license_none": "no license",
        "in_catalog": "in the catalog",
        "discover_move": "Trend",
        "move_up": "up from #{n}",
        "move_down": "down from #{n}",
        "move_same": "same place as in the previous search",
        "move_new": "new",
        "move_new_long": "new in the list",
        "discover_compared": (
            "Compared with the search of {date}: green arrow, up; red, down; yellow, same place; "
            "new, not in that list."
        ),
        "discover_home": "New on GitHub",
        "discover_all": "All {n} repositories",
        "discover_source": (
            "Source: the {github} search API. Descriptions are shown as written, without "
            "translation."
        ),
        "releases_title": "Recent releases",
        "releases_description": (
            "Stable versions that the catalog libraries published on PyPI in the last 7 days."
        ),
        "releases_lead": (
            "Stable versions that the catalog libraries published on PyPI in the last 7 days, "
            "newest first."
        ),
        "releases_range": (
            "Versions published from {since} to {until}, according to PyPI on {until}."
        ),
        "releases_stale": (
            "This list is from {date}: the latest updates failed and it may be out of date."
        ),
        "releases_empty": "No stable versions in these 7 days.",
        "releases_library": "Library",
        "releases_version": "Version",
        "releases_kind": "Change",
        "releases_category": "Category",
        "releases_link": "PyPI",
        "releases_home": "Recent releases",
        "releases_all": "All recent releases",
        "releases_source": (
            "Source: the {pypi} RSS feeds and JSON API. Pre-releases, yanked and deleted versions "
            "are left out."
        ),
        "kind_major": "major",
        "kind_minor": "minor",
        "kind_patch": "patch",
        "kind_date": "by date",
        "release_latest": "Latest version",
        "release_pre": "Pre-release",
        "finding": "{domain} went from {first} of catalog downloads in {y0} to {last} in {y1}.",
        "strata_alt": "Columns with the share of each domain per year. The legend has the values.",
        "strata_caption": (
            "Share of each domain in catalog downloads. Each column opens its year. A fainter "
            "column is a year in progress."
        ),
        "in_year": "in {year}",
        "trend_alt": "Share of PyPI over the last 36 closed months for {project}.",
        "catalog_title": "Libraries",
        "catalog_lead": "The eco-py catalog, by downloads in the last closed month.",
        "trend_col": "Share of PyPI, 36 months",
        "filter_label": "Filter by tag",
        "filter_count": "{shown} of {total} libraries",
        "search_label": "Search libraries",
        "finder_label": "Find a library",
        "finder_hint": "Suggestions appear as you type. Enter opens the first one.",
        "finder_go": "Go",
        "finder_one": "1 suggestion",
        "finder_many": "{n} suggestions",
        "finder_none": "No library matches “{q}”. The full list of {total} is below.",
        "search_jump": "Search or filter the {n} libraries",
        "catalog_description": (
            "The {n} libraries of the eco-py catalog by monthly downloads, with their category, "
            "trend and a search by name or tag."
        ),
        "python_description": (
            "Python versions: what each one brings, with its PEPs, support phase, end of life and "
            "latest patch."
        ),
        "compare_description": (
            "Compare up to four Python libraries on one chart of their share of PyPI downloads."
        ),
        "domain_description": (
            "{name} in the Python ecosystem: share of PyPI downloads per year, its categories and "
            "libraries."
        ),
        "category_description": (
            "{name} libraries for Python: share of PyPI downloads per year and the most downloaded."
        ),
        "last_month_col": "Last closed month",
        "movers_home": "Biggest gains in {year}",
        "movers_unit": "In share points.",
        "explore_domains": "Explore by domain",
        "libraries_count": "{n} libraries",
        "share_year_title": "Share of catalog downloads per year",
        "share_year_alt": "Bars with the share per year. The table has the same data.",
        "share_year_note": "A fainter bar is a year in progress.",
        "categories_title": "Categories",
        "categories_note_ytd": "Share of catalog downloads in {year}, year to date. Largest first.",
        "categories_note": "Share of catalog downloads in {year}. Largest first.",
        "categories_all": "All {n} categories, largest first",
        "libraries_col": "Libraries",
        "all_libraries": "All libraries",
        "top_libraries": "Most downloaded libraries",
        "in_domain": "Domain",
        "python_page_title": "Python releases",
        "python_lead": (
            "What each CPython version brings, how long it gets bug fixes and its latest patch."
        ),
        "phase_bugfix": "Bug fixes",
        "phase_security": "Security fixes only",
        "phase_supported": "Supported",
        "phase_end_of_life": "End of life",
        "phase_unknown": "Not published",
        "released_on": "Released {date}",
        "supported_until": "Supported until {date}",
        "latest_patch": "Latest patch",
        "in_development": "In development · may change",
        "development_summary": "Accepted PEPs so far: {accepted} · drafts: {drafts}.",
        "version_peps": "PEPs in this version ({n})",
        "accepted_peps": "Accepted PEPs ({n})",
        "pep_accepted": "Accepted",
        "earlier_versions": "Earlier versions",
        "python_sources": (
            "PEPs: {peps} (CC0) · Lifecycle: {eol}{read}. Highlights written by eco-py from each "
            "version's What's New."
        ),
        "python_read_on": " · read on {date}",
        "data_through": "Data through {date}",
        "released": "Released",
        "end_of_support": "End of support",
        "support_supported": "Supported",
        "support_end_of_life": "End of life",
        "support_unknown": "Not published",
        "lifecycle_alt": (
            "Bars from release to end of support per version. The table has the dates."
        ),
        "today": "today",
        "compare_title": "Compare libraries",
        "compare_lead": "Up to four libraries on one chart. The link keeps your selection.",
        "compare_add": "Add a library",
        "compare_button": "Add",
        "compare_remove": "Remove {project}",
        "compare_full": "Four libraries at most: remove one to add another.",
        "compare_unknown": "That library is not in the catalog.",
        "compare_empty": "Choose at least one library.",
        "compare_failed": "The data could not be loaded.",
        "compare_measure": "Measure",
        "compare_scale": "Scale",
        "measure_share": "Share of PyPI",
        "measure_downloads": "Downloads",
        "scale_linear": "Linear",
        "scale_log": "Logarithmic",
        "compare_alt": "Line chart of the selected libraries. The table has the same data.",
        "compare_noscript": "The comparator needs JavaScript. Each library page has its own data.",
        "compare_examples": "Examples",
        "compare_table": "Data table",
        "share_title": "Share of all PyPI downloads",
        "share_alt": "Line chart of the monthly share of PyPI.",
        "share_note": "Share is less affected by CI inflation than absolute downloads.",
        "stars_title": "GitHub stars",
        "stars_alt": "Line chart of accumulated stars per week.",
        "stars_note": (
            "History is net: it only counts people who still have the star, dated when they gave "
            "it. Old repositories can show a jump in their first week."
        ),
        "stars_total": "{total} stars in {repo}",
        "stars_shared": "This repository also publishes:",
        "stars_none": "No star data yet.",
        "no_repo": "No GitHub repository.",
        "renamed_from": "Formerly",
        "guide_title": "What it is for",
        "guide_use": "Used for",
        "guide_solves": "Problem it solves",
        "guide_why": "Why it helps",
        "guide_example": "A minimal example",
        "guide_note": "Written by eco-py as a starting point, not as a reference.",
        "guide_docs": "Official documentation",
        "renamed_to": "Now published as",
        "repository": "Repository",
        "source": "Data: ClickPy, from PyPI download logs.",
        "last_updated": "Last updated",
        "theme_dark": "Pythonista",
        "theme_light": "Pythoneer",
        "theme_to_dark": "Switch to the dark theme (Pythonista)",
        "theme_to_light": "Switch to the light theme (Pythoneer)",
        "made_by": "Made by",
        "skip": "Skip to content",
        "new_tab": "opens in a new tab",
        "site_description": (
            "How the Python ecosystem changed since 2017, year by year: downloads, share by domain "
            "and Python versions, from public data."
        ),
        "library_description": (
            "Downloads per month and share of PyPI downloads for {project}, with its full history."
        ),
        "year_description": (
            "The Python ecosystem in {year}: share by category, biggest movers, newcomers and "
            "Python version adoption."
        ),
        "not_found_title": "Page not found",
        "not_found_text": "This address does not exist on ecopy. It may have moved or have a typo.",
        "not_found_home": "Go to the home page",
        "source_code": "Source code",
        "update_failed": "Update failed: the latest ingest did not pass validation.",
        "update_failed_since": "Figures are from the last good update, on {date}.",
        "years_title": "The Python ecosystem, year by year",
        "compared_with": "Compared with the same number of days from {start} to {end}.",
        "methodology": "Methodology version {version}",
        "provisional": (
            "Provisional close: this year is not frozen yet, so its figures may still change."
        ),
        "methodology_title": "Methodology",
        "methodology_description": (
            "Sources, formulas, known biases and data problems behind every figure on ecopy."
        ),
        "volume_title": "Total downloads on PyPI",
        "volume_warning": (
            "This volume is inflated by CI and grows for reasons unrelated to popularity: it is "
            "not a measure of real users."
        ),
        "volume_alt": "Bar chart of total downloads per year. The table has the same data.",
        "volume_note": (
            "* Year with a change in data collection. A lighter bar is a year in progress."
        ),
        "against_previous": "against the previous period.",
        "growth_hidden": "Growth is not shown: the comparison crosses a change in data collection.",
        "discontinuity": "The volume has a discontinuity on",
        "share_break": "{year} mixes two ways of counting: since",
        "mover_break": (
            "Share points are compared with {year}, which mixes two ways of counting: since"
        ),
        "share_break_cause": (
            "PyPI no longer counts metadata files, and that hits libraries unevenly. Its shares "
            "are not fully comparable with earlier years."
        ),
        "mover_break_cause": (
            "PyPI no longer counts metadata files, and that hits libraries unevenly. These changes "
            "are not fully comparable with those of other years."
        ),
        "break_link": "Methodology",
        "shares_title": "Share by domain and category",
        "shares_alt": "Bar chart of the twelve largest categories. The table has all of them.",
        "catalog_share": (
            "Shares are over the eco-py catalog, which is {share} of all PyPI downloads this "
            "period."
        ),
        "category": "Category",
        "share": "Share",
        "package": "Package",
        "share_points": "Change (share points)",
        "position": "Position",
        "movers_title": "Movers",
        "movers_up": "Biggest gains",
        "movers_down": "Biggest losses",
        "movers_note": (
            "Packages most people never install on purpose (the Foundations category) are left "
            "out of this list."
        ),
        "no_previous": "Not available: 2017 has no complete previous year to compare with.",
        "newcomers_title": "New in the top 100",
        "top_position": "Position in PyPI",
        "no_newcomers": "No new packages this period.",
        "python_title": "Python versions",
        "python_alt": (
            "Bar chart of the Python versions with at least 1% of downloads. The table has all of"
            " them."
        ),
        "python_note": (
            "Closed months only. Without a version: {unknown}. Other values that are not CPython "
            "releases: {other}."
        ),
        "version": "Version",
        "leading_title": "Most used version per year",
        "timeline_title": "Python timeline",
        "event_release": "released",
        "event_end_of_life": "end of support",
        "no_events": "No releases or end of support this period.",
    },
    "es": {
        "switch_label": "English",
        "first_data": "Primer día con datos",
        "earlier_note": (
            "La serie empieza el {date}, la primera versión que sigue en PyPI. Antes el nombre "
            "tuvo {n} descargas de versiones que ya no están en PyPI; quedan fuera."
        ),
        "last_closed": "Último mes cerrado",
        "yearly_title": "Descargas por año",
        "monthly_title": "Descargas por mes",
        "year": "Año",
        "month": "Mes",
        "downloads": "Descargas",
        "status": "Estado",
        "package_start": "Desde el primer release",
        "source_gap": "Huecos de la fuente ({with_data} de {expected} días)",
        "degraded": "Días degradados ({degraded})",
        "ytd": "Año en curso",
        "in_progress": "En curso",
        "complete": "Completo",
        "no_data": "Sin datos",
        "chart_alt": "Gráfico de líneas de descargas por mes. La tabla tiene los mismos datos.",
        "in_progress_note": (
            "{month} en curso: {downloads} descargas en {days} de {total} días. La línea termina "
            "en el último mes cerrado."
        ),
        "discontinuity_mark": "discontinuidad",
        "main_nav": "Principal",
        "nav_years": "Años",
        "nav_libraries": "Librerías",
        "nav_compare": "Comparar",
        "nav_python": "Python",
        "nav_discover": "Descubrir",
        "discover_title": "Repos nuevos de Python que ganan estrellas",
        "discover_description": (
            "Repositorios de GitHub con Python como lenguaje principal, creados en los últimos 90 "
            "días y ordenados por estrellas."
        ),
        "discover_lead": (
            "Repositorios de GitHub con Python como lenguaje principal, creados en los últimos 90 "
            "días y ordenados por estrellas."
        ),
        "discover_criteria": (
            "Búsqueda del {date}: al menos 50 estrellas y 14 días de antigüedad; sin forks, "
            "repositorios archivados, templates ni mirrors; como máximo 2 por dueño."
        ),
        "discover_warning": (
            "Lista automática, no una recomendación: revisá el código antes de instalar nada."
        ),
        "discover_stale": (
            "Esta lista es del {date}: las últimas búsquedas fallaron y puede estar desactualizada."
        ),
        "discover_rank": "#",
        "discover_repo": "Repositorio",
        "discover_about": "Descripción",
        "discover_stars": "Estrellas",
        "discover_age": "Antigüedad",
        "days_count": "{n} días",
        "discover_license": "Licencia",
        "discover_topics": "Temas",
        "license_other": "otra / no identificada",
        "license_none": "sin licencia",
        "in_catalog": "en el catálogo",
        "discover_move": "Tendencia",
        "move_up": "subió desde el puesto {n}",
        "move_down": "bajó desde el puesto {n}",
        "move_same": "mismo puesto que en la búsqueda anterior",
        "move_new": "nuevo",
        "move_new_long": "nuevo en la lista",
        "discover_compared": (
            "Comparado con la búsqueda del {date}: flecha verde, subió; roja, bajó; amarilla, "
            "mismo puesto; nuevo, no estaba en esa lista."
        ),
        "discover_home": "Nuevos en GitHub",
        "discover_all": "Los {n} repositorios",
        "discover_source": (
            "Fuente: la API de búsqueda de {github}. Las descripciones se muestran como están "
            "escritas, sin traducir."
        ),
        "releases_title": "Releases recientes",
        "releases_description": (
            "Versiones estables que las librerías del catálogo publicaron en PyPI en los últimos "
            "7 días."
        ),
        "releases_lead": (
            "Versiones estables que las librerías del catálogo publicaron en PyPI en los últimos "
            "7 días, de la más nueva a la más vieja."
        ),
        "releases_range": "Versiones publicadas del {since} al {until}, según PyPI al {until}.",
        "releases_stale": (
            "Esta lista es del {date}: las últimas actualizaciones fallaron y puede estar "
            "desactualizada."
        ),
        "releases_empty": "No hubo versiones estables en estos 7 días.",
        "releases_library": "Librería",
        "releases_version": "Versión",
        "releases_kind": "Cambio",
        "releases_category": "Categoría",
        "releases_link": "PyPI",
        "releases_home": "Releases recientes",
        "releases_all": "Todos los releases recientes",
        "releases_source": (
            "Fuente: los feeds RSS y la API JSON de {pypi}. Quedan afuera las pre-releases y las "
            "versiones retiradas o borradas."
        ),
        "kind_major": "mayor",
        "kind_minor": "menor",
        "kind_patch": "parche",
        "kind_date": "por fecha",
        "release_latest": "Última versión",
        "release_pre": "Pre-release",
        "finding": (
            "{domain} pasó de {first} de las descargas del catálogo en {y0} a {last} en {y1}."
        ),
        "strata_alt": (
            "Columnas con la cuota de cada dominio por año. La leyenda tiene los valores."
        ),
        "strata_caption": (
            "Cuota de cada dominio sobre las descargas del catálogo. Cada columna abre su año. "
            "Una columna más tenue es un año en curso."
        ),
        "in_year": "en {year}",
        "trend_alt": "Cuota de PyPI de los últimos 36 meses cerrados de {project}.",
        "catalog_title": "Librerías",
        "catalog_lead": "El catálogo de eco-py, por descargas del último mes cerrado.",
        "trend_col": "Cuota de PyPI, 36 meses",
        "filter_label": "Filtrar por tag",
        "search_label": "Buscar librerías",
        "finder_label": "Buscar una librería",
        "finder_hint": "Las sugerencias aparecen al escribir. Enter abre la primera.",
        "finder_go": "Ir",
        "finder_one": "1 sugerencia",
        "finder_many": "{n} sugerencias",
        "finder_none": (
            "Ninguna librería coincide con «{q}». La lista completa de {total} está más abajo."
        ),
        "search_jump": "Buscar o filtrar las {n} librerías",
        "catalog_description": (
            "Las {n} librerías del catálogo de eco-py por descargas mensuales, con su categoría, "
            "tendencia y un buscador por nombre o tag."
        ),
        "python_description": (
            "Versiones de Python: qué trae cada una, con sus PEPs, fase de soporte, fin de vida y "
            "último parche."
        ),
        "compare_description": (
            "Compará hasta cuatro librerías de Python en un gráfico de su cuota de las descargas "
            "de PyPI."
        ),
        "domain_description": (
            "{name} en el ecosistema Python: cuota de las descargas de PyPI por año, sus "
            "categorías y librerías."
        ),
        "category_description": (
            "Librerías de Python de {name}: cuota de las descargas de PyPI por año y las más "
            "descargadas."
        ),
        "filter_count": "{shown} de {total} librerías",
        "last_month_col": "Último mes cerrado",
        "movers_home": "Mayores subas de {year}",
        "movers_unit": "En puntos de cuota.",
        "explore_domains": "Explorar por dominio",
        "libraries_count": "{n} librerías",
        "share_year_title": "Cuota de las descargas del catálogo por año",
        "share_year_alt": "Barras con la cuota por año. La tabla tiene los mismos datos.",
        "share_year_note": "Una barra más tenue es un año en curso.",
        "categories_title": "Categorías",
        "categories_note_ytd": (
            "Cuota de las descargas del catálogo en {year}, año en curso. De mayor a menor."
        ),
        "categories_note": "Cuota de las descargas del catálogo en {year}. De mayor a menor.",
        "categories_all": "Las {n} categorías, de mayor a menor",
        "libraries_col": "Librerías",
        "all_libraries": "Todas las librerías",
        "top_libraries": "Librerías más descargadas",
        "in_domain": "Dominio",
        "python_page_title": "Versiones de Python",
        "python_lead": (
            "Qué trae cada versión de CPython, hasta cuándo recibe correcciones y cuál es su "
            "último parche."
        ),
        "phase_bugfix": "Correcciones",
        "phase_security": "Solo seguridad",
        "phase_supported": "Con soporte",
        "phase_end_of_life": "Sin soporte",
        "phase_unknown": "No publicado",
        "released_on": "Salió el {date}",
        "supported_until": "Soporte hasta {date}",
        "latest_patch": "Último parche",
        "in_development": "En desarrollo · puede cambiar",
        "development_summary": "PEPs aceptados hasta hoy: {accepted} · en borrador: {drafts}.",
        "version_peps": "PEPs de esta versión ({n})",
        "accepted_peps": "PEPs aceptados ({n})",
        "pep_accepted": "Aceptado",
        "earlier_versions": "Versiones anteriores",
        "python_sources": (
            "PEPs: {peps} (CC0) · Ciclo de vida: {eol}{read}. Destacados redactados por eco-py a "
            "partir del What's New de cada versión."
        ),
        "python_read_on": " · consultados el {date}",
        "data_through": "Datos hasta el {date}",
        "released": "Lanzamiento",
        "end_of_support": "Fin de soporte",
        "support_supported": "Con soporte",
        "support_end_of_life": "Sin soporte",
        "support_unknown": "No publicado",
        "lifecycle_alt": (
            "Barras de lanzamiento a fin de soporte por versión. La tabla tiene las fechas."
        ),
        "today": "hoy",
        "compare_title": "Comparar librerías",
        "compare_lead": "Hasta cuatro librerías en un gráfico. El enlace conserva tu selección.",
        "compare_add": "Agregar una librería",
        "compare_button": "Agregar",
        "compare_remove": "Quitar {project}",
        "compare_full": "Cuatro librerías como máximo: quitá una para agregar otra.",
        "compare_unknown": "Esa librería no está en el catálogo.",
        "compare_empty": "Elegí al menos una librería.",
        "compare_failed": "No se pudieron cargar los datos.",
        "compare_measure": "Medida",
        "compare_scale": "Escala",
        "measure_share": "Cuota de PyPI",
        "measure_downloads": "Descargas",
        "scale_linear": "Lineal",
        "scale_log": "Logarítmica",
        "compare_alt": (
            "Gráfico de líneas de las librerías elegidas. La tabla tiene los mismos datos."
        ),
        "compare_noscript": (
            "El comparador necesita JavaScript. Cada ficha tiene sus propios datos."
        ),
        "compare_examples": "Ejemplos",
        "compare_table": "Tabla de datos",
        "share_title": "Cuota de todas las descargas de PyPI",
        "share_alt": "Gráfico de líneas de la cuota mensual de PyPI.",
        "share_note": "La cuota se ve menos afectada por la inflación de CI que las descargas.",
        "stars_title": "Estrellas en GitHub",
        "stars_alt": "Gráfico de líneas de las estrellas acumuladas por semana.",
        "stars_note": (
            "La historia es neta: solo cuenta a quienes conservan la estrella, fechada cuando la "
            "dieron. Los repos viejos pueden mostrar un salto en su primera semana."
        ),
        "stars_total": "{total} estrellas en {repo}",
        "stars_shared": "Este repositorio también publica:",
        "stars_none": "Todavía sin datos de estrellas.",
        "no_repo": "Sin repositorio en GitHub.",
        "renamed_from": "Antes",
        "guide_title": "Para qué sirve",
        "guide_use": "Se usa para",
        "guide_solves": "Qué resuelve",
        "guide_why": "Por qué conviene",
        "guide_example": "Un ejemplo mínimo",
        "guide_note": "Redactado por eco-py como punto de partida, no como referencia.",
        "guide_docs": "Documentación oficial",
        "renamed_to": "Ahora se publica como",
        "repository": "Repositorio",
        "source": "Datos: ClickPy, a partir de los registros de descargas de PyPI.",
        "last_updated": "Última actualización",
        "theme_dark": "Pythonista",
        "theme_light": "Pythoneer",
        "theme_to_dark": "Cambiar al tema oscuro (Pythonista)",
        "theme_to_light": "Cambiar al tema claro (Pythoneer)",
        "made_by": "Hecho por",
        "skip": "Saltar al contenido",
        "new_tab": "se abre en una pestaña nueva",
        "site_description": (
            "Cómo cambió el ecosistema Python desde 2017, año por año: descargas, cuota por "
            "dominio y versiones de Python, con datos públicos."
        ),
        "library_description": (
            "Descargas por mes y cuota de las descargas de PyPI de {project}, con toda su historia."
        ),
        "year_description": (
            "El ecosistema Python en {year}: cuota por categoría, mayores subas, recién llegados y "
            "adopción de versiones de Python."
        ),
        "not_found_title": "Página no encontrada",
        "not_found_text": (
            "Esta dirección no existe en ecopy. Puede haberse movido o tener un error."
        ),
        "not_found_home": "Ir a la portada",
        "source_code": "Código fuente",
        "update_failed": "Actualización fallida: la última ingesta no pasó la validación.",
        "update_failed_since": "Las cifras son las de la última actualización válida, del {date}.",
        "years_title": "El ecosistema Python, año por año",
        "compared_with": "Comparado con la misma cantidad de días, del {start} al {end}.",
        "methodology": "Versión metodológica {version}",
        "provisional": (
            "Cierre provisional: este año todavía no está congelado y sus cifras pueden cambiar."
        ),
        "methodology_title": "Metodología",
        "methodology_description": (
            "Fuentes, fórmulas, sesgos conocidos y problemas de los datos detrás de cada cifra de "
            "ecopy."
        ),
        "volume_title": "Descargas totales en PyPI",
        "volume_warning": (
            "Este volumen está inflado por CI y crece por razones ajenas a la popularidad: no "
            "mide usuarios reales."
        ),
        "volume_alt": (
            "Gráfico de barras de descargas totales por año. La tabla tiene los mismos datos."
        ),
        "volume_note": (
            "* Año con un cambio en la recolección de datos. Una barra más clara es un año en "
            "curso."
        ),
        "against_previous": "contra el período anterior.",
        "growth_hidden": (
            "El crecimiento no se muestra: la comparación cruza un cambio en la recolección de "
            "datos."
        ),
        "discontinuity": "El volumen tiene una discontinuidad el",
        "share_break": "{year} mezcla dos formas de contar: desde el",
        "mover_break": (
            "Los puntos de cuota se comparan con {year}, que mezcla dos formas de contar: desde el"
        ),
        "share_break_cause": (
            "PyPI ya no cuenta los archivos de metadatos y eso no pega parejo en todas las "
            "librerías. Sus cuotas no son del todo comparables con años anteriores."
        ),
        "mover_break_cause": (
            "PyPI ya no cuenta los archivos de metadatos y eso no pega parejo en todas las "
            "librerías. Estos cambios no son del todo comparables con los de otros años."
        ),
        "break_link": "Metodología",
        "shares_title": "Cuota por dominio y categoría",
        "shares_alt": (
            "Gráfico de barras de las doce categorías más grandes. La tabla las tiene todas."
        ),
        "catalog_share": (
            "Las cuotas son sobre el catálogo de eco-py, que representa {share} de las descargas "
            "de PyPI en este período."
        ),
        "category": "Categoría",
        "share": "Cuota",
        "package": "Paquete",
        "share_points": "Cambio (puntos de cuota)",
        "position": "Posición",
        "movers_title": "Movers",
        "movers_up": "Mayores subas",
        "movers_down": "Mayores bajas",
        "movers_note": (
            "Los paquetes que casi nadie instala a propósito (la categoría Infraestructura base) "
            "no entran en esta lista."
        ),
        "no_previous": (
            "No disponible: 2017 no tiene un año anterior completo con el cual comparar."
        ),
        "newcomers_title": "Nuevos en el top 100",
        "top_position": "Posición en PyPI",
        "no_newcomers": "Sin paquetes nuevos en este período.",
        "python_title": "Versiones de Python",
        "python_alt": (
            "Gráfico de barras de las versiones de Python con al menos 1 % de las descargas. La "
            "tabla las tiene todas."
        ),
        "python_note": (
            "Solo meses cerrados. Sin versión: {unknown}. Otros valores que no son versiones de "
            "CPython: {other}."
        ),
        "version": "Versión",
        "leading_title": "Versión más usada por año",
        "timeline_title": "Línea de tiempo de Python",
        "event_release": "lanzamiento",
        "event_end_of_life": "fin de soporte",
        "no_events": "Sin lanzamientos ni fin de soporte en este período.",
    },
}


def label(slug: str, labels: Mapping, lang: str) -> str:
    return labels.get(slug, {}).get(lang) or slug
