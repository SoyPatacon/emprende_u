# Emprende U

Directorio móvil de emprendimientos universitarios. Desde el catálogo se puede encontrar una oferta, consultar el perfil del emprendimiento y abrir WhatsApp para acordar la compra. Las tutorías y los trabajos universitarios incluyen materia, modalidad y tarifa. Los precios se expresan en pesos colombianos.

**Puesta en marcha completa:** [guía paso a paso de Supabase, Render, Gmail y APK](CONFIGURACION.md).

## Funciones

- **Cuentas con rol.** Comprador, vendedor y administrador. Cada cuenta puede subir una foto de perfil opcional; la del vendedor también aparece en el perfil público de su emprendimiento. El vendedor indica su universidad y un WhatsApp con indicativo internacional; el nombre elegido identifica su emprendimiento en el catálogo.
- **Publicaciones.** Cada oferta tiene foto, categoría, precio y descripción. Las categorías **Tutorías** y **Trabajos universitarios** piden además materia, modalidad y unidad de tarifa.
- **Gestión propia.** Desde **Mis publicaciones** el vendedor edita, pausa, elimina o cambia el stock con un toque.
- **Búsqueda y filtros.** Búsqueda por texto, categorías y filtros por universidad.
- **Contacto por WhatsApp.** El botón de la ficha abre WhatsApp con el número del vendedor. El teléfono no aparece en el catálogo y solo se entrega a usuarios con sesión.
- **Perfil del emprendimiento.** Reúne su foto, sus publicaciones y las reseñas recibidas.
- **Favoritos y reseñas.** Los compradores guardan ofertas y escriben reseñas.
- **Avisos de reposición.** Cuando una oferta agotada vuelve a estar disponible, quienes la tenían en favoritos reciben un aviso en la campana. Son notificaciones dentro de la aplicación, consultadas al abrir la bandeja; no se usan servicios push.
- **Moderación.** Los compradores reportan publicaciones y el administrador resuelve los reportes en **Cuenta → Administración**.
- **Varias universidades.** Se incluyen Universidad de los Llanos, Universidad Cooperativa y Universidad Santo Tomás, en Villavicencio. Administración puede añadir otras.
- **Recuperación de contraseña.** Enlace por correo con vencimiento de 30 minutos, un solo uso y revocación de las sesiones anteriores.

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

Abre **http://127.0.0.1:8000**. Para empezar con una base vacía ejecuta `python run.py` sin `--demo`. El modo de muestra agrega seis ofertas ficticias con fotografías ilustrativas y cuentas sin acceso; se puede repetir sin duplicar las publicaciones. Para mantener separadas varias instalaciones, define `EU_DATABASE` antes de iniciarlas.

Copia `.env.example` a `.env`: se carga automáticamente. `DATABASE_URL` selecciona PostgreSQL; sin ella se usa SQLite exclusivamente para desarrollo local en `data/emprende.sqlite3`.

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
| Persistencia y seguridad | `server/core.py`, `server/postgres.py`, `server/schema.postgres.sql` | PostgreSQL en producción, SQLite local opcional; transacciones, contraseñas, permisos e imágenes. |
| Recuperación | `server/mail.py` | Gmail API por HTTPS, enlaces de 30 minutos, tokens almacenados como hash y revocación de sesiones. |
| Operación local | `server/manage.py`, `run.py` | Inicializa tablas, crea el primer administrador, carga ejemplos opcionales y arranca el servidor de desarrollo. |
| Interfaz compartida | `web/index.html`, `web/app.js`, `web/style.css` | HTML accesible, navegación por vistas, formularios, filtros, estados de carga y movimiento. JavaScript gestiona la interacción, el redimensionado previo de fotos y las llamadas a la API. |
| Android | `android/app/src/main/java/co/emprendeu/mobile/MainActivity.java` | WebView de Android, selector de imágenes del sistema, historial, reintento y apertura externa de WhatsApp. |
| iOS | `ios/EmprendeU/App.swift`, `ios/project.yml` | Cliente SwiftUI con WKWebView, gestos de navegación, acceso al selector de fotos y apertura externa de WhatsApp. |
| Pruebas | `tests/test_directory.py` | Recorre las rutas reales de FastAPI con varias sesiones y una base temporal aislada. |

**Ejemplo de una reposición.** El botón de disponibilidad envía `PATCH /api/listings/{id}` con `{"field":"stock","value":true}`. Python verifica la propiedad, bloquea las escrituras concurrentes y compara el stock anterior. Si una oferta visible pasa de agotada a disponible, inserta un aviso por favorito. La base confirma ambos cambios en una transacción; un reintento no duplica avisos.

**Ejemplo de permisos.** El catálogo devuelve nombre público, universidad, categoría y campos de la oferta. El teléfono se obtiene por una ruta separada, `GET /api/listings/{id}/contact`, que exige sesión. Una publicación pausada u oculta queda excluida de la búsqueda pública, incluso para quien conserve el enlace a su foto.

## Clientes móviles

Android e iOS muestran el mismo frontend desde **un origen HTTPS de confianza** y requieren conexión al servidor. Los cambios de catálogo, cuentas y fotos se comparten entre plataformas. Solo la navegación y la integración con el dispositivo están en Java y Swift; la lógica de negocio sigue en Python.

El origen se compila dentro de cada cliente. Mientras sea una URL fija, como la de Render, el APK se compila una sola vez y deja de caducar.

### Android

**Emulador local:** ejecuta `python run.py` y compila desde `android/` con `gradlew.bat -PeuOrigin=http://10.0.2.2:8000 assembleDebug`. Instala con `adb install -r app/build/outputs/apk/debug/app-debug.apk`. Solo debug permite HTTP y depuración de WebView; release exige HTTPS. Este APK local depende del servidor del computador.

Necesitas Android SDK 35, Java 17 y Gradle 8.9. El proyecto usa Android Gradle Plugin 8.7.3 y admite Android 8 o superior. En `android/` ejecuta, sustituyendo el dominio por tu servidor HTTPS (en Windows usa `gradlew.bat`):

```bash
./gradlew -PeuOrigin=https://TU-DOMINIO assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

También puedes importar `android/` en Android Studio con Gradle 8.9 local y definir `euOrigin` en las propiedades locales de Gradle. Para generar AAB de distribución, configura tu firma en el entorno privado de compilación. La app permite la navegación interna al origen configurado y deriva `wa.me` al sistema. El selector de documentos permite subir imágenes sin solicitar acceso general al almacenamiento.

#### Instalar el APK en tu teléfono

El archivo que se copia es `android/app/build/outputs/apk/debug/app-debug.apk`. El mismo APK sirve para el emulador y para un teléfono con Android 8 o superior: no tiene librerías nativas ni variantes por arquitectura.

**Por cable, como almacenamiento**

1. Conecta el teléfono y elige **Transferencia de archivos** en la notificación de USB.
2. Copia `app-debug.apk` a la carpeta **Descargas**.
3. Ábrelo desde **Archivos** y acepta **Instalar apps desconocidas** para esa aplicación. Si Play Protect advierte, elige **Instalar de todos modos**.

**Por la nube**

Envía el APK por Google Drive, Telegram o correo y ábrelo desde el teléfono. Es la vía más rápida si no quieres activar la depuración.

**Con adb por USB**

```bash
# Una vez: Ajustes → Información del teléfono → toca "Número de compilación" siete veces
# Opciones de desarrollador → activa Depuración USB y acepta la huella RSA
adb devices
adb install -r android/app/build/outputs/apk/debug/app-debug.apk
```

**Con adb sin cable (Android 11 o superior)**

Activa **Depuración inalámbrica** en Opciones de desarrollador, vincula el teléfono con el código de seis dígitos y ejecuta:

```bash
adb pair 192.168.1.20:37000
adb connect 192.168.1.20:41000
adb install -r android/app/build/outputs/apk/debug/app-debug.apk
```

Reinstalar con `-r` conserva la sesión y los datos; `adb uninstall co.emprendeu.mobile` los borra. Este APK está firmado con la clave de depuración: sirve para probar y compartir por enlace, no para publicar en Play Store. Solo hay que recompilarlo si cambia el origen HTTPS o el código de la app.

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

| Variable | Uso |
|---|---|
| `DATABASE_URL` | Conexión PostgreSQL de Supabase, con `sslmode=require`. Prioritaria frente a SQLite. |
| `EU_DATABASE` | Solo desarrollo local: ruta SQLite, por defecto `data/emprende.sqlite3`. |
| `EU_PUBLIC_ORIGIN` | Origen HTTPS público usado en los enlaces de recuperación. |
| `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, `GMAIL_REFRESH_TOKEN`, `GMAIL_SENDER` | Credenciales OAuth de Gmail API y correo emisor; solo en el servidor. |
| `EU_OPERATOR` | Nombre público del responsable, mostrado en los textos legales. |
| `EU_PRIVACY_EMAIL` | Correo público para solicitudes de privacidad. |
| `EU_DEV_HTTP` | Solo el valor `1` permite cookies de sesión por HTTP para desarrollo. `run.py` lo habilita únicamente al escuchar en loopback. En producción dejar sin definir. |

Las fotos se guardan en la misma base que las publicaciones (BYTEA en PostgreSQL). Un reinicio del servidor no las borra cuando `DATABASE_URL` apunta a Supabase. Los secretos viven en `.env` local o en las variables del hosting; nunca en el APK. El esquema se inicializa automáticamente. Respaldar PostgreSQL con `pg_dump`; las fotos quedan incluidas. En Render se rechaza el arranque sin `DATABASE_URL` para evitar guardar datos en disco efímero.

### Hosting gratuito recomendado: Render + Supabase

El APK guarda el origen HTTPS en `BuildConfig.ORIGIN`. Para que el primer APK siga funcionando sin reinstalarlo, el servidor debe vivir en una URL fija. `render.yaml` define ese servicio.

1. Publica el repositorio en GitHub. En la carpeta del proyecto: `git init`, `git add .` y `git commit -m "Emprende U"`. Crea el repositorio remoto y ejecuta `git push`. `.venv/` y `data/` ya están ignorados.
2. En Render elige **New → Blueprint**, conecta el repositorio y aplica `render.yaml`. El servicio queda en `https://<nombre>.onrender.com`. Si ese nombre ya está ocupado, cámbialo en `render.yaml` antes de aplicar.
3. Configura `DATABASE_URL` con la conexión Supabase descrita abajo, `EU_OPERATOR`, `EU_PRIVACY_EMAIL`, `EU_PUBLIC_ORIGIN` y las variables Gmail si usarás recuperación. No definas `EU_DEV_HTTP`: en producción la cookie debe viajar solo por HTTPS.
4. El servidor inicializa tablas y universidades al arrancar. Para agregar muestras opcionales, ejecuta `python -m server.manage demo` localmente con `.env` apuntando a Supabase; no es necesario para comenzar.
5. Compila el APK una sola vez con esa URL desde `android/`: `./gradlew -PeuOrigin=https://<nombre>.onrender.com assembleDebug` (en Windows, `gradlew.bat`). A partir de ahí, el mismo archivo sigue funcionando aunque reinicies el servidor o el computador.

Render ejecuta este proyecto como **Web Service dinámico**, no como sitio estático. Su disco gratuito es efímero; por eso se perdía SQLite. La recomendación es mantener FastAPI en Render gratuito y guardar cuentas, publicaciones y fotos en PostgreSQL de Supabase Free. El servicio puede dormirse y el primer acceso tardar. Supabase Free también tiene cuotas y puede pausar proyectos inactivos; no equivale a disponibilidad ilimitada. Consulta los límites vigentes en [Render](https://render.com/docs/free) y [Supabase](https://supabase.com/pricing).

#### Conectar Supabase

1. Crea un proyecto Free en Supabase y guarda la contraseña de PostgreSQL.
2. En **Connect → Session pooler**, copia la URI PostgreSQL (compatible con IPv4). Sustituye la contraseña, codificando los caracteres especiales como URL, y añade `?sslmode=require`.
3. Guarda la URI como `DATABASE_URL` en `.env` o Render. Usa el usuario servidor `postgres.<project-ref>` de esa conexión, no la clave pública `anon`.
4. Ejecuta `python -m server.manage init` o inicia el servidor. Se crean tablas y tres universidades. El esquema activa RLS sin políticas públicas: el frontend solo accede a FastAPI, nunca directamente a las tablas de Supabase.
5. Crea una cuenta desde la app. Comprueba que permanece tras reiniciar FastAPI. No se importan los usuarios anteriores, tal como se solicitó.

El conector está preparado; crear el proyecto y proporcionar la URI es necesario para activar la persistencia externa. Los datos locales no se transfieren automáticamente. Para comenzar vacío en una instalación concreta: `python -m server.manage reset-users`. Este comando elimina **todos** sus usuarios, publicaciones, favoritos, reseñas, avisos, reportes y sesiones; conserva universidades. Nunca se ejecuta automáticamente al desplegar.

#### Recuperación de contraseña con Gmail

Se usa **Gmail API por HTTPS**, evitando depender de puertos SMTP que algunos hostings gratuitos bloquean. El correo destinatario puede ser Gmail u otro proveedor.

1. En Google Cloud crea un proyecto, habilita **Gmail API** y configura la pantalla de consentimiento OAuth.
2. Crea un cliente OAuth web. Para obtener el refresh token manualmente puedes usar [OAuth Playground](https://developers.google.com/oauthplayground), con tus propias credenciales y su URL como redirect autorizado.
3. Autoriza únicamente `https://www.googleapis.com/auth/gmail.send` con la cuenta que enviará los mensajes. Intercambia el código por tokens y guarda el **refresh token**.
4. Completa `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, `GMAIL_REFRESH_TOKEN`, `GMAIL_SENDER` y `EU_PUBLIC_ORIGIN` (el dominio HTTPS de Render).
5. Prueba **Cuenta → Olvidé mi contraseña** con un correo registrado. El enlace vence en 30 minutos, solo se usa una vez y cierra las sesiones previas. Si falta la configuración, se muestra un aviso explícito.

En modo OAuth de pruebas Google puede caducar el refresh token a los siete días para este alcance. Configura el consentimiento para tu uso definitivo según los requisitos de Google. No se necesita la contraseña habitual de Gmail. Las pruebas automáticas simulan el envío; la entrega real requiere estas credenciales.

## Identidad visual y animación

El tema sigue la universidad de la cuenta: **Llanos rojo**, **Cooperativa verde menta**, **Santo Tomás azul cobalto**. En registro se previsualiza al cambiar de universidad. Para visitantes se usa la universidad del filtro; sin selección se muestra un tema neutro negro. Los botones principales, categorías seleccionadas, favoritos guardados y marcadores de navegación usan el tema. La menta utiliza texto oscuro para mantener contraste. Los enlaces legales y acciones de texto permanecen negros; los estados de validación conservan su significado verde/rojo.

El catálogo utiliza dos columnas en teléfonos, tres a partir de 680 px y cuatro a partir de 920 px. El panel principal destaca la publicación más reciente. La fotografía aporta color sobre una interfaz neutra. La tipografía solicita Inter y dispone de una alternativa de sistema si el dispositivo carece de ella.

El movimiento es discreto: la publicación destacada aparece en una secuencia breve, las fichas tienen entrada suave, la foto responde al puntero y los controles reaccionan al tacto. Los skeletons acompañan las consultas y los botones muestran un indicador circular mientras se ejecuta una acción. La preferencia del sistema de reducir movimiento suprime los desplazamientos y los bucles. Las variables de color y la curva de movimiento están al inicio de la hoja de estilos.

## Seguridad, términos y privacidad

- **Contraseñas.** Se almacenan como hashes scrypt con sal aleatoria por cuenta (`N=32768, r=8, p=3`) y se comparan en tiempo constante.
- **Sesiones.** Usan tokens opacos aleatorios, de los que solo se guarda el hash. Caducan en siete días y se revocan al cerrar sesión. La cookie es HttpOnly, SameSite=Strict y Secure por defecto.
- **Recuperación.** Los enlaces vencen en 30 minutos, se guardan como hash, solo se usan una vez y revocan las sesiones anteriores.
- **Permisos.** La API comprueba el rol y la propiedad antes de permitir cambios.
- **Consultas.** Los datos de usuario se enlazan como parámetros del motor de base de datos. La selección de campos para cambiar disponibilidad o pausa usa sentencias predefinidas.
- **Peticiones.** Las escrituras requieren una cabecera propia y no se habilitan permisos CORS entre orígenes. Los intentos de autenticación se limitan por dirección de conexión y correo. Detrás de un proxy, configura solo las direcciones de proxy de confianza.
- **Fotos.** Se validan, se redimensionan y se vuelven a codificar en WebP antes de guardarse. Se limita el tamaño de las peticiones.
- **Base de datos.** En Supabase se activa RLS sin políticas públicas. La app accede mediante una conexión PostgreSQL del servidor, no con las claves públicas del Data API.
- **Interfaz.** Los textos de los usuarios se escapan al insertarlos. El directorio público del servidor es únicamente `web/`.

En **Cuenta** y en **Registro** se pueden consultar los **Términos y condiciones** y la **Política de privacidad**. El registro exige aceptación y conserva la versión aceptada. Antes de abrir el servicio al público, completa responsable y correo, revisa que las condiciones reflejen la operación real y define cómo atenderás las solicitudes recibidas.

## Pruebas

```bash
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
```

Los siete escenarios de integración incluyen permisos, universidades, filtros, imágenes, publicaciones, favoritos, reposiciones, reseñas, moderación y recuperación de contraseña (caducidad, uso único y revocación de sesiones). Usan SQLite temporal y envío Gmail simulado. El código JavaScript se revisa con `node --check web/app.js`.

Para ejecutar los mismos escenarios con PostgreSQL, define `EU_TEST_POSTGRES` con una URI de pruebas antes de ejecutar unittest. Cada escenario crea y elimina su propio esquema `test_<uuid>`; necesita permiso CREATE SCHEMA. No usa las tablas de la aplicación. Para probar el APK debug mediante CDP: obtén su PID con `adb shell pidof co.emprendeu.mobile`, ejecuta `adb forward tcp:9222 localabstract:webview_devtools_remote_<PID>` y luego `node tests/android_smoke.mjs`. El script crea una cuenta de prueba e imprime su correo para eliminarla después. `EU_SCREENSHOTS` permite indicar una carpeta externa para capturas.

### Estructura y limpieza

`server/`, `web/`, `android/`, `ios/` y `tests/` contienen código necesario; `web/assets/` contiene las fotografías de muestra usadas por `--demo` y las pruebas. `.venv/` es el entorno local y `data/` contiene los datos locales. Las carpetas `__pycache__/`, `android/.gradle/` y los intermediarios de `android/app/build/` son regenerables y están ignoradas por Git. El APK de prueba se conserva en `android/app/build/outputs/apk/debug/app-debug.apk`.

Las carpetas móviles contienen los proyectos fuente. Las compilaciones firmadas y la validación en dispositivos se realizan con el servidor HTTPS y los SDK correspondientes.

### Referencias técnicas

- [Almacenamiento de contraseñas · OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- [Parametrización de consultas · OWASP](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)
- [Compatibilidad de Android Gradle Plugin 8.7 · Android Developers](https://developer.android.com/build/releases/past-releases/agp-8-7-0-release-notes)
- [Generación del proyecto de Xcode · XcodeGen](https://github.com/yonaskolb/XcodeGen)
