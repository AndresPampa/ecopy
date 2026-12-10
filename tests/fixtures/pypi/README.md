# Fixtures de PyPI

- `sqlparse_releases.xml`: `https://pypi.org/rss/project/sqlparse/releases.xml` del 2026-12-10, recortado a 3 ítems.
  `<author>` reemplazado por `user@example.com` (el original trae el email del autor) y el `pubDate` de 0.6.0
  pasado a `-0000` para cubrir las dos formas de UTC que usa el feed.
