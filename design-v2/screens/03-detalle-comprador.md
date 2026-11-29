# 03 · Detalle de publicación (vista del comprador / usuario)
Se muestra cuando el usuario NO es el dueño de la publicación.
**Acción primaria:** "Escribir por WhatsApp" (único botón relleno).
**Estructura:** imagen a ancho completo 270px alto con IconButtons flotantes (blancos, `--shadow-float`): **Atrás** (izq., `aria-label="Volver al catálogo"`) y **Guardar en favoritos** (der., corazón; `aria-pressed` según estado) → eyebrow categoría (uppercase 13, ls .12em) → título 28/700 → precio 24/700 → Tags (Disponible, Presencial, Tarifa por hora) → descripción 16 (interlineado 1.5) → fila del vendedor (avatar 44, nombre 600, universidad 14 muted, chevron; lleva al perfil) → botón primario WhatsApp → enlace texto muted "Reportar publicación" centrado → BottomNav (Explorar activo).
**v1 → v2:** eliminar fila "Volver al catálogo" y botón negro "Guardar en favoritos"; eliminar el recuadro "no aplica"; "Presencial · Tarifa por hora" pasa a Tags; "Reportar" baja a enlace discreto y separado.
**Estados:** Agotada = Tag "Agotado" y el botón WhatsApp pasa a secundario con texto "Preguntar por disponibilidad"; guardado = corazón relleno + toast breve "Guardado en favoritos".
**Aceptación:** el CTA es visible sin scroll en pantallas ≥ 700px de alto o queda inmediatamente tras el vendedor; "Reportar" abre confirmación de 2 botones.
