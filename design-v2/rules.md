# Reglas de diseño (obligatorias en todo cambio de UI)

1. **Una acción primaria por pantalla**: el único botón relleno azul (`--color-primary`). Secundarias = outline o texto. Destructivas = rojo, separadas y al final.
2. **Sin duplicados**: lo que ya está en la barra inferior (Explorar, Académico, Favoritos, Cuenta) o en el header (Avisos) no se repite como fila o botón en otra pantalla.
3. **Menos botones visibles**: máx. 2 secundarios; el resto va en icono, menú "⋯" (hoja inferior) o pantalla interna. Diálogos: 2 botones.
4. **Jerarquía**: título de pantalla 32/700 → sección 22/700 → cuerpo 16/400 → apoyo 14 muted. Sin texto superior (eyebrow) que repita el título.
5. **Espacio antes que bordes**: grupos separados con 8/16/24/32; contenedores con fondo `--color-surface`, no una caja con borde por fila.
6. **Targets ≥ 48px** (44 mínimo para iconos con área táctil ampliada) y ≥ 8px entre targets.
7. **Contraste** texto normal ≥ 4.5:1; estado nunca solo por color (icono o texto).
8. **Formularios**: etiqueta visible, error bajo el campo y solo tras interactuar/enviar, se limpia al corregir, nunca borrar lo escrito.
9. **Un solo estilo de icono** (trazo 1.8, 22px). Sin emojis como iconos. Iconos sin texto llevan `aria-label`.
10. **Datos técnicos humanizados** (user-agent → "Android 14 · Chrome"; fechas → "Vence 4 dic").
11. **Estados vacío/cargando/error** definidos para cada lista.
12. **No cambiar la lógica de negocio ni las rutas del backend**: este paquete solo cambia presentación y la ubicación de acciones existentes.
