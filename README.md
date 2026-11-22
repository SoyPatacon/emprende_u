# Emprende U

Directorio móvil de emprendimientos universitarios. Desde el catálogo se puede encontrar una oferta, consultar el perfil del emprendimiento y abrir WhatsApp para acordar la compra. Las tutorías y los trabajos universitarios incluyen materia, modalidad y tarifa. Los precios se expresan en pesos colombianos.

## Funciones

- **Cuentas con rol.** Comprador, vendedor y administrador. El vendedor indica su universidad y un WhatsApp con indicativo internacional; el nombre elegido identifica su emprendimiento en el catálogo.
- **Publicaciones.** Cada oferta tiene foto, categoría, precio y descripción. Las categorías **Tutorías** y **Trabajos universitarios** piden además materia, modalidad y unidad de tarifa.
- **Gestión propia.** Desde **Mis publicaciones** el vendedor edita, pausa, elimina o cambia el stock con un toque.
- **Búsqueda y filtros.** Búsqueda por texto, categorías y filtros por universidad.
- **Contacto por WhatsApp.** El botón de la ficha abre WhatsApp con el número del vendedor. El teléfono no aparece en el catálogo y solo se entrega a usuarios con sesión.
- **Perfil del emprendimiento.** Reúne sus publicaciones y las reseñas recibidas.
- **Favoritos y reseñas.** Los compradores guardan ofertas y escriben reseñas.
- **Avisos de reposición.** Cuando una oferta agotada vuelve a estar disponible, quienes la tenían en favoritos reciben un aviso en la campana. Son notificaciones dentro de la aplicación, consultadas al abrir la bandeja; no se usan servicios push.
- **Moderación.** Los compradores reportan publicaciones y el administrador resuelve los reportes en **Cuenta → Administración**.
- **Varias universidades.** La universidad inicial es la Universidad de los Llanos, en Villavicencio. Administración puede añadir otras.

## Ejecutar en el computador

Requisitos: Python 3.12 y acceso a internet para instalar las dependencias. Desde la carpeta del proyecto, crea el entorno virtual y actívalo:

```bash
python -m venv .venv
```

En Windows PowerShell usa `.\.venv\Scripts\Activate.ps1`. En macOS o Linux usa `source .venv/bin/activate`. Luego:

```bash
python -m pip install -r requirements.txt
python run.py --demo
```

Abre **http://127.0.0.1:8000**.

El modo `--demo` agrega seis ofertas ficticias con fotografías ilustrativas y cuentas sin acceso; se puede repetir sin duplicar las publicaciones. Para empezar con una base vacía, omite `--demo` en la primera ejecución. Para mantener separadas varias instalaciones, define `EU_DATABASE` antes de iniciarlas.

### Recorrido de uso

1. En **Cuenta → Crear una cuenta**, escoge **Vendedor** e indica universidad y WhatsApp.
2. En **Cuenta → Crear publicación**, sube una foto y completa los datos de la oferta.
3. En otro navegador o en una sesión privada, crea una cuenta de comprador, filtra por universidad, busca la oferta y guárdala en favoritos.
4. Desde la cuenta del vendedor marca la oferta como agotada y luego repón el stock. El comprador verá el aviso al abrir la campana.
5. Para probar la moderación, crea un administrador local con `python -m server.manage admin`, inicia sesión con esa cuenta, reporta una publicación como comprador y resuélvela en **Cuenta → Administración**.

## Cómo funciona el código

| Componente | Punto de entrada | Responsabilidad |
|---|---|---|
| Servidor Python | `server/app.py` | Sirve la interfaz y la API del mismo origen. Valida sesiones, permisos y propiedad. Gestiona ofertas, filtros, moderación, reseñas y reposiciones. |
| Validación | `server/models.py` | Define los datos aceptados por cada operación. Rechaza campos extra, categorías inválidas y servicios académicos incompletos. |
| Persistencia y seguridad | `server/core.py`, `server/schema.sql` | Abre una conexión SQLite por operación, activa claves foráneas, verifica contraseñas, comprueba acceso y normaliza las imágenes. |
| Operación local | `server/manage.py`, `run.py` | Inicializa tablas, crea el primer administrador, carga ejemplos opcionales y arranca el servidor de desarrollo. |
| Interfaz compartida | `web/index.html`, `web/app.js`, `web/style.css` | HTML accesible, navegación por vistas, formularios, filtros, estados de carga y movimiento. JavaScript gestiona la interacción, el redimensionado previo de fotos y las llamadas a la API. |
| Android | `android/app/src/main/java/co/emprendeu/mobile/MainActivity.java` | WebView de Android, selector de imágenes del sistema, historial, reintento y apertura externa de WhatsApp. |
| iOS | `ios/EmprendeU/App.swift`, `ios/project.yml` | Cliente SwiftUI con WKWebView, gestos de navegación, acceso al selector de fotos y apertura externa de WhatsApp. |
| Pruebas | `tests/test_directory.py` | Recorre las rutas reales de FastAPI con varias sesiones y una base temporal aislada. |

**Ejemplo de una reposición.** El botón de disponibilidad envía `PATCH /api/listings/{id}` con `{"field":"stock","value":true}`. Python lee la identidad desde la sesión, verifica la propiedad, bloquea la transacción de escritura y compara el stock anterior. Si una oferta visible pasa de agotada a disponible, inserta un aviso por cada favorito. Un reintento con el mismo valor no duplica avisos. SQLite confirma ambos cambios en una sola transacción.

**Ejemplo de permisos.** El catálogo devuelve nombre público, universidad, categoría y campos de la oferta. El teléfono se obtiene por una ruta separada, `GET /api/listings/{id}/contact`, que exige sesión. Una publicación pausada u oculta queda excluida de la búsqueda pública, incluso para quien conserve el enlace a su foto.

## Clientes móviles

Android e iOS muestran el mismo frontend desde **un origen HTTPS de confianza** y requieren conexión al servidor. Los cambios de catálogo, cuentas y fotos se comparten entre plataformas. Solo la navegación y la integración con el dispositivo están en Java y Swift; la lógica de negocio sigue en Python.

El origen se compila dentro de cada cliente. Mientras sea una URL fija, el APK se compila una sola vez y no caduca.

### Android

Necesitas Android SDK 35, Java 17 y Gradle 8.9. El proyecto usa Android Gradle Plugin 8.7.3 y admite Android 8 o superior. En `android/` ejecuta, sustituyendo el dominio por el de tu servidor (en Windows usa `gradlew.bat`):

```bash
./gradlew -PeuOrigin=https://TU-DOMINIO assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

La app permite la navegación interna al origen configurado y deriva `wa.me` al sistema. El selector de documentos permite subir imágenes sin solicitar acceso general al almacenamiento. El APK de depuración sirve para probar y compartir, no para publicar en Play Store.

### iOS

En macOS instala Xcode con un simulador iOS 16 o posterior y XcodeGen (`brew install xcodegen`). En `ios/EmprendeU/App.swift` sustituye el valor de `DirectoryView.origin` por el origen HTTPS público del servidor. Luego:

```bash
cd ios
xcodegen generate
open EmprendeU.xcodeproj
```

Selecciona **EmprendeU**, un simulador y **Run**. Para un iPhone físico, establece tu **Team** y un **Bundle Identifier** propio en Signing & Capabilities.

## Despliegue y configuración

En un host con almacenamiento persistente, instala las dependencias y configura las variables con el gestor de procesos del servidor. Arranca Python y pon un proxy HTTPS con certificado válido delante del puerto local:

```bash
python -m server.manage init
python -m uvicorn server.app:app --host 127.0.0.1 --port 8000
```

El repositorio incluye `render.yaml` para desplegar en Render. En el plan gratuito el disco es efímero: cuentas, publicaciones y fotos se pierden en cada reinicio o despliegue. Para conservarlas se necesita un disco persistente montado en `data/`.

| Variable | Uso |
|---|---|
| `EU_DATABASE` | Ruta privada del archivo SQLite. Por defecto, `data/emprende.sqlite3`. Mantén el directorio, el diario y las copias de seguridad fuera del directorio web. |
| `EU_OPERATOR` | Nombre público del responsable, mostrado en los textos legales. |
| `EU_PRIVACY_EMAIL` | Correo público para solicitudes de privacidad. |
| `EU_DEV_HTTP` | Solo el valor `1` permite cookies de sesión por HTTP para desarrollo. `run.py` lo habilita únicamente al escuchar en loopback. En producción, déjala sin definir. |

El proyecto no requiere API keys. Las dos variables legales son datos públicos por diseño. Los secretos de infraestructura se configuran fuera del repositorio. Limita el acceso al archivo SQLite a la cuenta del proceso. Para respaldar una base en uso, utiliza la API de copia en línea de SQLite e incluye las fotos, que se almacenan en la propia base. El esquema inicial se crea automáticamente; para ampliaciones futuras hay que versionar las migraciones.

## Identidad visual y animación

El catálogo usa dos columnas en teléfonos, tres a partir de 680 px y cuatro a partir de 920 px. El panel principal destaca la publicación más reciente. La fotografía aporta el color sobre una interfaz neutra. La tipografía solicita Inter y tiene una alternativa de sistema si el dispositivo carece de ella.

El movimiento es discreto: la publicación destacada aparece en una secuencia breve, las fichas tienen entrada suave, la foto responde al puntero y los controles reaccionan al tacto. Los skeletons acompañan las consultas y los botones muestran un indicador circular mientras se ejecuta una acción. La preferencia del sistema de reducir movimiento suprime los desplazamientos y los bucles. Las variables de color y la curva de movimiento están al inicio de la hoja de estilos.

## Seguridad, términos y privacidad

- **Contraseñas.** Se almacenan como hashes scrypt con sal aleatoria por cuenta (`N=32768, r=8, p=3`) y se comparan en tiempo constante.
- **Sesiones.** Usan tokens opacos aleatorios, de los que solo se guarda el hash. Caducan en siete días y se revocan al cerrar sesión. La cookie es HttpOnly, SameSite=Strict y Secure por defecto.
- **Permisos.** La API comprueba el rol y la propiedad antes de permitir cambios.
- **Consultas.** Los datos de usuario se enlazan como parámetros de SQLite. La selección de campos para cambiar disponibilidad o pausa usa sentencias predefinidas.
- **Peticiones.** Las escrituras requieren una cabecera propia y no se habilitan permisos CORS entre orígenes. Los intentos de autenticación se limitan por dirección de conexión y correo. Detrás de un proxy, configura solo las direcciones de proxy de confianza.
- **Fotos.** Se validan, se redimensionan y se vuelven a codificar en WebP antes de guardarse. Se limita el tamaño de las peticiones.
- **Interfaz.** Los textos de los usuarios se escapan al insertarlos. El directorio público del servidor es únicamente `web/`.

En **Cuenta** y en **Registro** se pueden consultar los **Términos y condiciones** y la **Política de privacidad**. El registro exige aceptación y conserva la versión aceptada. Antes de abrir el servicio al público, completa responsable y correo, revisa que las condiciones reflejen la operación real y define cómo atenderás las solicitudes recibidas.

## Pruebas

```bash
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
```

Los cinco escenarios de integración cubren acceso anónimo y autenticado al contacto, propiedad entre vendedores, altas de universidades, filtros, carga de imágenes, edición y pausa, eliminación, favoritos, reposiciones idempotentes, reseñas y moderación. Cada ejecución crea sus propios datos temporales. El código JavaScript también puede revisarse con `node --check web/app.js`.
