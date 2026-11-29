# 04 · Detalle de publicación (vista del dueño / administrador)
Se muestra cuando el usuario ES el dueño. Es la misma pantalla que el detalle del comprador con otras acciones. **No mostrar** WhatsApp, Guardar en favoritos, Reportar ni el bloque "Emprendimiento / vendedor" (es su propia publicación).
**Acción primaria:** "Editar publicación" (único botón relleno azul).
**Estructura:** imagen 270px con IconButtons: **Atrás** (izq.) y **Más opciones ⋯** (der., `aria-label="Más opciones"`, abre la hoja de menú) → eyebrow categoría → título 28/700 → precio 24/700 → **StatusChip** "● Disponible ⌄" (botón de 44px; abre la hoja "Estado") → nota 14 muted según estado → descripción → botón primario "Editar publicación" → BottomNav (Explorar activo).
**Nota por estado:** Disponible "Visible para todos los estudiantes." · Pausada "Oculta para los compradores." · Agotada "Visible con la etiqueta Agotado."
**StatusChip colores:** Disponible = `success`; Pausada = `warning`; Agotada = `surface` + texto ink. Siempre con texto.
**v1 → v2:** los botones Editar / Marcar agotado / Pausar / Eliminar (4 botones negros/outline) + WhatsApp + Guardar + Reportar pasan a: 1 botón primario (Editar) + selector de estado + menú ⋯ (Eliminar).
**Por qué hoja inferior y no abanico (speed-dial):** el abanico oculta acciones tras un gesto, genera targets pequeños y poco etiquetados y es difícil de usar con lector de pantalla; la hoja inferior mantiene etiquetas visibles, targets de 56px y cierre claro.
**Aceptación:** una sola acción relleno; ninguna acción destructiva visible fuera del menú; el estado actual se ve sin abrir nada.
