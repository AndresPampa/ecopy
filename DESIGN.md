# Design — ecopy

Dirección **Estratos** (Etapa 4). Los valores están en `src/ecopy/site/static/site.css`; la razón y
la evidencia, en `docs/design/etapa-4-librerias-y-comparador.md`.

## Idea

El dato es la interfaz: la portada es la cuota por dominio, año por año, y cada columna abre su año.

## Color

- Claro y oscuro son selecciones separadas, no una inversión.
- Cada dominio tiene un color fijo en todo el sitio (`--d-*`). El orden naranja, violeta, aqua, amarillo
  y azul está validado con `validate_palette.js`: cambiarlo exige validar de nuevo.
- Datos e IA lleva el color cálido y va sobre la base, porque es el dominio que cuenta la historia.
- El color sigue a la entidad: en el comparador, una librería conserva su color al quitar otra.

## Tema

Pythoneer es el tema claro y Pythonista el oscuro. Sin elección guardada manda el sistema operativo.
El botón nombra el tema al que cambia y su punto usa la tinta del tema actual.

## Marca

"eco-py" en la tipografía del sitio; el guion es una serpiente de un solo trazo, en tinta, con el ojo del
color de Datos e IA. Ondula como una serie de datos. Va inline en `_base.html` con clases, sin `style`.
El favicon es la misma serpiente sobre una placa oscura, con colores fijos y sin `<style>` propio.

## Tipografía

Fuentes del sistema. Monoespaciada solo para nombres de paquete, que son código.

## Listados

- En Libraries, arriba de la tabla: un bloque por dominio con su color, su cuota y todas sus categorías
  (cantidad de librerías y cuota del último año). Debajo, plegado, el ranking de las 40 categorías con una
  barra medida contra la mayor; la barra tiene un piso para que ninguna cuota desaparezca.
- Libraries empieza con un buscador (combobox ARIA, "Accessible Rich Internet Applications"): sugiere hasta 8
  librerías mientras se escribe (nombre exacto, después las que empiezan así, después las que lo contienen;
  `-`, `_`, `.` y espacios cuentan igual) y abre la ficha solo al elegir con Enter, clic o "Ir". Cada sugerencia
  lleva el nombre en monoespaciada y la categoría con su color; en móvil la categoría va debajo. Sin JavaScript
  el bloque queda oculto y sigue el filtro de la tabla.
- Toda lista ordenada por cuota muestra la cuota: si muestra otra cifra, el orden parece desordenado.
- Descubrir muestra el movimiento contra la búsqueda semanal anterior, como un ranking musical: flecha SVG
  verde si subió (con los puestos), roja si bajó, amarilla si mantuvo el puesto y "nuevo" si no estaba. Cada
  flecha lleva su texto para lectores de pantalla. Colores `--move-*`, con 4,5:1 o más sobre el fondo en los dos
  temas; en el claro, el amarillo es ocre (#8a6100) porque el amarillo puro no llega.

## Gráficos

- Los porcentajes y los puntos de cuota llevan 3 decimales: con menos, las cuotas chicas salían 0,0 %.
- Sin doble eje. Sin puntos en cada dato. Líneas de 2 px y rejilla tenue.
- El mes en curso nunca se dibuja como punto de la línea: es una franja con su texto.
- Las discontinuidades son una línea vertical rotulada, sin atribuirles causa.
- Sparklines: cuota de PyPI, 36 meses cerrados, escala propia y la magnitud al lado.
- SVG generado en Python con atributos y clases; ECharts para lo interactivo. Nada inline.

## Movimiento

Variante B, elegida el 2026-12-17 entre tres vistas previas (A, continuidad; B, estratos; C, serpiente).

- El momento central es el dato: las columnas de la portada suben desde la base del gráfico, año tras año
  (30 ms entre columnas, 640 ms cada una); los sparklines de "Mayores subas" se dibujan y el punto final aparece
  después (en /library/ no: serían 500 a la vez); las barras del ranking de categorías crecen desde cero.
- Entre páginas, transición de vista entre documentos: la cabecera queda quieta y el contenido entra en 260 ms.
  Sin soporte (Firefox), la navegación es la de siempre.
- Filas, enlaces, botones y el cambio de tema cambian de color en 150 a 200 ms.
- Todo lo que se mueve va dentro de `prefers-reduced-motion: no-preference` (lo exige un test); los cambios de
  color quedan para todos. Las animaciones solo definen el punto de partida: el estado final es el normal, así
  que nada queda oculto si una animación no corre.
- Solo CSS, sin scripts ni estilos inline: la CSP no cambia.
