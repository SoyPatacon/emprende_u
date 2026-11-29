Aplica el rediseño v2 de Emprende U descrito en `design-v2/`. Trabaja así:

1. **Explora primero** (sin editar): localiza el frontend de la app (vistas/plantillas, CSS, JS) y el componente o archivo de cada pantalla: Explorar, Académico, Detalle de publicación, Cuenta, Seguridad, Iniciar sesión y los diálogos. Resume en una tabla `pantalla → archivos` y muéstramela.
2. **Tokens**: importa `design-v2/tokens.css` (o intégralo en tu hoja de estilos global) y migra colores, tipografía, espaciado y radios a esas variables. Haz commit solo de este paso.
3. **Componentes compartidos** según `design-v2/components.md`: Header (campana en icono), BottomNav, SearchField único, Chip, ProductCard (sin badge "Disponible"), ServiceRow, botones (primary/secondary/text/danger), Banner, ListGroup, Sheet, Dialog, Field.
4. **Pantallas, una por una**, en este orden y con un commit por pantalla, siguiendo su archivo en `design-v2/screens/`:
   01 Explorar → 02 Académico → 03 Detalle (comprador) → 04 Detalle (dueño) + 04b menú, 04c estado, 04d eliminar → 05 Cuenta → 06 Seguridad → 07 Diálogo cerrar sesión → 08 Iniciar sesión.
   La vista del dueño se muestra cuando el usuario autenticado es el autor de la publicación; reutiliza los endpoints existentes de editar, pausar, marcar agotado y eliminar (no crees nuevos salvo que falten, y avísame).
5. **Verifica** tras cada pantalla con el criterio de aceptación de su archivo y con `design-v2/rules.md` (una acción primaria, sin duplicados, targets ≥ 48px, contraste, errores solo tras interactuar). Compara visualmente con `design-v2/reference/emprende-u-v2.html`.
6. **Reglas**: no cambies lógica de negocio, rutas ni base de datos; conserva `aria-label`, `alt` y textos existentes salvo los que la especificación cambia; marca dudas con `TODO(design-v2)`.
7. Al terminar, entrega un resumen: archivos tocados, qué se eliminó de cada pantalla y qué quedó pendiente.

Empieza por el paso 1 y espera mi confirmación antes de editar.
