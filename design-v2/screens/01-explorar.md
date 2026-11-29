# 01 · Explorar (catálogo)
**Acción primaria:** abrir una publicación (tocar una tarjeta). No hay botón relleno.
**Estructura (orden):** Header → título "Explorar" 32/700 → SearchField ("Buscar en el campus…") → Chips (Todo, Comida, Ropa, Joyería / oro, …) → tarjeta compacta "Lo nuevo" → título de sección "Catálogo del campus" 22/700 → grilla 2×N de ProductCard → BottomNav (Explorar activo).
**Tarjeta "Lo nuevo":** fila de 88px, fondo `--color-surface`, radio 20, padding 12: imagen 64×64 radio 12 + "Lo nuevo" 12/600 primary + título 16/600 + emprendedor 14 muted. Toda la tarjeta lleva a la publicación.
**v1 → v2:** quitar texto "DIRECTORIO UNIVERSITARIO"; fusionar buscador + Filtros; "Avisos" pasa a icono; el hero grande pasa a tarjeta compacta; quitar badge "Disponible" de cada tarjeta.
**Estados:** cargando = esqueletos de tarjeta; vacío = "No encontramos resultados" + botón texto "Limpiar filtros"; error = mensaje + "Reintentar".
**Aceptación:** sin scroll horizontal de página; al volver desde el detalle se conserva scroll y filtros; targets ≥ 48.
