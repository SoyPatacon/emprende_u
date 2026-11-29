# Componentes v2 (medidas para 390px de ancho; márgenes laterales 18px)

Todos usan `tokens.css`. Fuente Inter 400/600/700.

## Header
Fila 390×~64, padding 10×18, borde inferior 1px `--color-border`. Izquierda: logo 36×36 (radio 10) + "Emprende U" 22/700 (ls -.03em). Derecha: **IconButton Avisos** 44×44, fondo `--color-surface`, campana 22px, punto rojo 10px (con borde blanco 2px) solo si hay avisos; `aria-label="Avisos"`. Ya no lleva texto "Avisos".

## BottomNav (4 destinos, siempre icono + etiqueta)
Explorar · Académico · Favoritos · Cuenta. Borde superior 1px, padding 8×12. Cada ítem: pastilla 56×32 (radio 16) con icono 22px, etiqueta 12px debajo. Activo: pastilla `--color-primary-soft`, icono `--color-primary`, etiqueta 700 `--color-ink`. Inactivo: etiqueta `--color-muted`. `aria-current="page"` en el activo.

## SearchField (reemplaza buscador + botón Filtros)
Un solo campo 52px alto, radio 28, fondo `--color-surface`, padding 0×18: icono lupa 22 + placeholder 17 muted (flex 1) + icono filtros 22 (botón con `aria-label="Filtros"`, área táctil 44). Sin cajas separadas.

## Chip (filtro)
Alto ~40, padding 10×18, radio pill. Inactivo: borde 1px `--color-border`, texto 500. Activo: fondo `--color-primary`, texto blanco 600. Fila con scroll horizontal, gap 10, sin scrollbar visible; el último chip se corta para sugerir scroll.

## ProductCard (grilla 2 columnas, gap 12 horizontal / 20 vertical)
Imagen cuadrada 1:1 radio 16 → categoría 13 muted (margen 6) → título 16/600 (máx. 2 líneas, no recortar si cabe) → precio 16/700. **Sin badge "Disponible"**; solo mostrar badge si el estado es "Agotada" (etiqueta "Agotado") o "Pausada" (solo visible para el dueño).

## ServiceRow (lista en Académico)
Miniatura 84×84 radio 14 + columna: categoría 13 muted, título 17/600, precio/tarifa 16/700. Separador 1px entre filas.

## Botones (alto 48, radio pill, texto 16/600, ancho 100% salvo indicación)
- `btn-primary`: fondo `--color-primary`, texto blanco. **Uno por pantalla.**
- `btn-secondary`: fondo blanco, borde 1.5px `--color-ink`.
- `btn-text`: sin fondo, texto `--color-primary`, alto 44 mínimo.
- `btn-danger-outline`: borde 1.5px `--color-danger`, texto `--color-danger`.
- `btn-danger`: fondo `--color-danger`, texto blanco (solo en confirmación de diálogo).
Estados: pressed = oscurecer 8% (sin mover layout); disabled = opacidad .45 + no interactivo; loading = spinner y deshabilitado.

## Banner (aviso suave)
Fondo `--color-warning-soft`, texto `--color-warning-ink` 15, radio 16, padding 12×16, texto + **un** enlace subrayado a la derecha.

## ListGroup (filas de menú)
Contenedor `--color-surface` radio 20, padding 0×16. Fila: icono 24 `--color-primary` + título 16/600 (+ subtítulo 14 muted) + chevron 18 muted, padding 14×0, divisor 1px entre filas, sin divisor en la última. Toda la fila es un target de 56px.

## Sheet (hoja inferior)
Fondo blanco, radio 24 24 0 0, `--shadow-sheet`, "grab handle" 40×4, scrim `--color-scrim` sobre el resto (tocar fuera = cerrar). Opciones de 56px de alto, texto 17, subtítulo 14 muted, divisor 1px; destructiva al final en `--color-danger`. Selector: radio de 22px a la derecha. Cierre: tocar fuera, deslizar hacia abajo o botón atrás del sistema.

## Dialog (confirmación)
Centrado, radio 28, padding 24, ancho = pantalla − 36. Título 24/700, texto 17, **2 botones** en fila (Cancelar secundario + acción). Nunca 3 botones.

## Field (formulario)
Etiqueta 17/600 arriba (siempre visible), input 52px, radio 14, borde 1.5px `--color-input-border`, padding 0×16. Error: borde `--color-danger` + texto 15 danger debajo con `role="alert"`; aparece solo al salir del campo o al enviar y se quita al corregir. Contraseña: icono ojo (44px) para mostrar/ocultar. Permitir pegar y autocompletar.

## Tag / StatusChip
Tag: fondo `--color-surface`, radio pill, 14px, padding 6×12. Éxito: `--color-success-soft` / `--color-success-ink`. Pendiente: `--color-warning-soft` / `--color-warning-ink`. Siempre con texto (no solo color).
