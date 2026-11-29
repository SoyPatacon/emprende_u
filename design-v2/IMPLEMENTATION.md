# Implementación v2

## Decisiones del usuario
- Tema neutral negro sin sesión; colores universitarios existentes con sesión, incluido texto oscuro sobre menta. Los tokens semánticos se vinculan a `--accent` y variables relacionadas.
- Se omite «Ver como comprador».
- Un solo commit final en inglés (`redesign: ...`), sin push solicitado.
- Favoritos y Avisos adoptan la nueva jerarquía.

## Aplicado
- Tokens en `web/redesign.css`, componentes y adaptación responsive en `web/style.css`.
- Header con campana, indicador de avisos, navegación inferior, buscador integrado, filtros y tarjetas cuadradas sin «Disponible».
- Académico en filas; destacado compacto; conservación de filtros por lista, posición de regreso y recuperación de páginas cargadas.
- Detalles diferenciados por propiedad; favoritos flotantes, WhatsApp y reporte para comprador; editar, selector de estado y menú de eliminación para dueño.
- Cambio de estado y eliminación con «Deshacer», mediante endpoints existentes.
- Perfil con edición de foto en hoja inferior, banner de verificación y ajustes; publicaciones con accesos Activas/Borradores/Papelera.
- Sesiones humanizadas y detalles técnicos desplegables; confirmaciones de dos botones con foco en Cancelar.
- Login con recuperación junto a contraseña, control de visibilidad, validación en línea y enlaces legales compactos.
- Favoritos con filtros y tarjetas; Avisos con filas, etiquetas y acción secundaria.

## Verificado
- `node --check web/app.js` y `node --check tests/browser_security.mjs`.
- `node tests/performance_frontend.mjs`: PASS.
- `node tests/browser_redesign.mjs`: PASS en Edge headless, API simulada exclusivamente en memoria. Comprueba 320/390/768/1280 px, temas, ausencia de desbordamiento, regreso con scroll, formularios, acciones del dueño, deshacer estado/eliminación, foco de diálogos, Favoritos y Avisos.
- Comparación visual de capturas de catálogo, cuenta, detalle del dueño y avisos, con la maqueta HTML local.
- Los fixtures fotográficos de pruebas ya no dependen de los assets `sample*.webp` eliminados por el usuario.

## Pendientes / bloqueos previos
- `TODO(design-v2)`: pruebas de integración Python bloqueadas por el esquema del commit base: `sessions.id` no existe en bases recién creadas.
- `TODO(design-v2)`: `tests/browser_security.mjs` no arranca su servidor temporal porque `users.email_verified` no existe. Las migraciones retiradas al regresar al commit anterior no se han reintroducido.
- `TODO(design-v2)`: `core.session()` del backend actual no devuelve `email_verified` ni `mfa_enabled`; la fidelidad de esos estados depende de corregir ese contrato por separado.
- Queda pendiente validar la app con API real una vez corregido el esquema, y comprobar Android/iOS, botón Atrás del sistema con hojas abiertas, lector de pantalla y ampliación de texto.
- No se han modificado el backend ni las bases de datos de la aplicación. Las pruebas usan bases temporales o respuestas en memoria.
