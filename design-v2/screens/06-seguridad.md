# 06 · Seguridad
**Acción primaria:** ninguna (pantalla de gestión). Solo una acción destructiva al final.
**Estructura:** Header → fila de volver "‹ Mi cuenta" → título "Seguridad" → ListGroup: fila Correo (correo + StatusChip "Pendiente" o "Verificado") y, si pendiente, enlace texto "Enviar enlace de verificación" → sección "Sesiones activas" 22/700 → filas de sesión → `<details>` "Ver detalles técnicos" (aquí va el user-agent crudo) → botón `btn-danger-outline` "Cerrar sesión en todos los dispositivos" → BottomNav (Cuenta activo).
**Fila de sesión:** título ("Este dispositivo" / "Otro dispositivo") 600 + apoyo 14 muted humanizado: "Android 14 · Chrome · iniciada 27 nov" / "Vence 3 dic, 8:50 a. m."; derecha: "Activa" (verde, texto) para la actual o enlace texto danger "Cerrar" para las otras. Toda la fila ≥ 56px, "Cerrar" con área táctil 48.
**v1 → v2:** quitar botones negros grandes por sesión; humanizar fechas y user-agent; un solo botón peligroso al final.
**Aceptación:** "Cerrar" abre el diálogo 07; "Cerrar en todos" abre un diálogo equivalente con texto "Se cerrará tu sesión en todos los dispositivos, incluido este."
