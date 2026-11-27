# Emprende U

Desarrollé Emprende U como un directorio de emprendimientos universitarios. Su objetivo es reunir productos, servicios y tutorías en un mismo lugar para que los estudiantes puedan encontrar una oferta y contactar al vendedor por WhatsApp.

La aplicación permite explorar publicaciones por categoría y universidad, consultar el perfil de un emprendimiento, guardar favoritos y escribir reseñas. La compra se acuerda directamente entre comprador y vendedor: el directorio no procesa pagos ni administra entregas. Los precios se muestran en pesos colombianos.

## Funcionalidades

- **Cuentas y roles:** comprador, vendedor y administrador, con universidad y foto de perfil opcional.
- **Catálogo:** búsqueda por texto, categorías, universidad y disponibilidad, con paginación de 24 publicaciones.
- **Publicaciones:** foto, título, descripción, precio y estado de disponibilidad. Las tutorías y los trabajos universitarios incluyen materia, modalidad y unidad de tarifa.
- **Gestión del vendedor:** creación, edición, pausa, eliminación y actualización de disponibilidad de sus publicaciones.
- **Perfil del emprendimiento:** nombre, foto, universidad, publicaciones y reseñas.
- **Contacto:** apertura de WhatsApp. El número se entrega únicamente a usuarios con sesión, mediante una ruta distinta del catálogo público.
- **Favoritos:** publicaciones guardadas y avisos dentro de la aplicación cuando una oferta agotada vuelve a estar disponible.
- **Moderación:** reportes de publicaciones y revisión por parte del administrador.
- **Universidades:** Universidad de los Llanos, Universidad Cooperativa y Universidad Santo Tomás como datos iniciales. Administración permite agregar otras.
- **Recuperación de contraseña:** enlace enviado por Gmail API, válido durante 30 minutos y de un solo uso.
- **Información legal:** términos y política de privacidad accesibles desde la interfaz.
- **Acceso protegido:** confirmación de contraseña al registrarse, mostrar/ocultar contraseña y bloqueo temporal tras cinco fallos de acceso en diez minutos. Los errores de formulario se muestran al enviar, nunca mientras se escribe.
- **Correo verificado:** enlace de un solo uso válido por 24 horas; se exige verificación para publicar, editar publicaciones y escribir reseñas.
- **Seguridad de la cuenta:** sesiones activas con dispositivo y vencimiento, cierre individual o de todas las sesiones y segundo factor TOTP obligatorio para administrar, con códigos de recuperación.
- **Prevención de pérdidas:** confirmaciones explícitas, aviso por cambios sin guardar, borradores privados en el servidor y papelera recuperable durante siete días.

## Arquitectura

Organicé el proyecto alrededor de un servidor compartido y una interfaz web reutilizable. Los clientes móviles muestran esa misma interfaz y delegan en el sistema operativo funciones como seleccionar una imagen o abrir WhatsApp.

```text
Navegador / WebView Android / WKWebView iOS
                    │
                    │ HTTPS: interfaz, imágenes y API
                    ▼
             FastAPI · server/app.py
                    │
       ┌────────────┼────────────────┐
       ▼            ▼                ▼
  models.py      core.py          mail.py
  Validación     Datos y          Correo mediante
                 permisos         Gmail API
                    │
          ┌─────────┴──────────┐
          ▼                    ▼
    SQLite local        PostgreSQL / Supabase
    Desarrollo          Producción
```

Elegí esta distribución para mantener las reglas del negocio en un único lugar. Las cuentas, los permisos, las publicaciones y los avisos se resuelven en Python. HTML, CSS y JavaScript se encargan de presentar la información y recoger las acciones del usuario. Java y Swift contienen las integraciones de cada plataforma.

La interfaz y la API se sirven desde el mismo origen. El navegador no se conecta directamente a Supabase: las consultas pasan por FastAPI. Los clientes móviles necesitan conexión con el servidor.

### Tecnologías

| Tecnología | Uso en el proyecto |
|---|---|
| Python 3.12 | Lógica del servidor, administración y herramientas auxiliares |
| FastAPI y Uvicorn | Rutas HTTP, validación de peticiones y ejecución del servicio |
| Pydantic | Modelos de entrada, tipos y restricciones de los formularios |
| PostgreSQL y Psycopg | Persistencia en producción y consultas parametrizadas |
| SQLite | Base de datos para desarrollo local |
| Pillow | Validación, redimensionado y conversión de imágenes |
| HTML, CSS y JavaScript | Interfaz compartida, navegación y comunicación con la API |
| Java y Android WebView | Cliente Android |
| SwiftUI y WKWebView | Cliente iOS |
| Gradle y XcodeGen | Configuración y construcción de los clientes móviles |

## Estructura y jerarquía de carpetas

Separé las carpetas por responsabilidad: servidor, presentación, plataformas móviles, pruebas y herramientas. Así, por ejemplo, un cambio en las reglas de una publicación se localiza en `server/`, mientras que un ajuste visual corresponde a `web/`.

```text
Proyecto_final_app/
├── server/                     Servidor y reglas del negocio
│   ├── __init__.py             Identifica el paquete Python
│   ├── app.py                  Aplicación FastAPI y rutas HTTP
│   ├── core.py                 Base de datos, sesiones, permisos e imágenes
│   ├── models.py               Modelos de validación de entrada
│   ├── postgres.py             Adaptador SQL y pool de conexiones
│   ├── mail.py                 Recuperación por correo con Gmail API
│   ├── security.py             Verificación, sesiones y segundo factor
│   ├── publishing.py           Borradores privados y papelera
│   ├── manage.py               Comandos de administración
│   ├── schema.sql              Esquema de SQLite
│   └── schema.postgres.sql     Esquema de PostgreSQL
├── web/                        Interfaz que comparten los clientes
│   ├── index.html             Estructura inicial del documento
│   ├── app.js                 Vistas, eventos, formularios y llamadas HTTP
│   ├── style.css              Diseño adaptable, temas y animaciones
│   └── assets/                Logotipos y fotografías de muestra
├── android/                    Proyecto nativo Android
│   ├── app/
│   │   ├── build.gradle       SDK, identificador y origen del servidor
│   │   └── src/
│   │       ├── main/
│   │       │   ├── AndroidManifest.xml
│   │       │   ├── java/co/emprendeu/mobile/MainActivity.java
│   │       │   └── res/       Iconos y recursos Android
│   │       └── debug/         Configuración exclusiva de depuración
│   ├── gradle/wrapper/        Versión y lanzador de Gradle
│   ├── build.gradle          Plugin de compilación
│   ├── settings.gradle       Repositorios y módulos
│   ├── gradlew               Lanzador para macOS/Linux
│   └── gradlew.bat           Lanzador para Windows
├── ios/                        Proyecto nativo iOS
│   ├── EmprendeU/App.swift    Aplicación SwiftUI y navegador integrado
│   └── project.yml           Definición del proyecto para XcodeGen
├── scripts/
│   └── build_logo.py         Generación de logotipo web e iconos Android
├── tests/
│   ├── test_directory.py     Pruebas de integración del servidor
│   ├── performance_frontend.mjs  Pruebas de carga y caché de la interfaz
│   └── android_smoke.mjs     Recorrido sobre un WebView Android de prueba
├── data/                       Datos locales, excluidos de Git
├── .venv/                      Entorno Python local, excluido de Git
├── .vscode/                    Preferencias locales del editor
├── .env                        Variables privadas de esta instalación
├── .env.example                Plantilla de configuración sin secretos
├── .gitignore                  Reglas de exclusión de Git
├── .python-version             Versión de Python del proyecto
├── requirements.txt            Dependencias del servidor
├── requirements-test.txt       Dependencias para las pruebas
├── run.py                      Arranque de desarrollo local
├── render.yaml                 Definición del servicio en Render
├── CONFIGURACION.md            Guía de configuración y despliegue
└── README.md                   Descripción y funcionamiento del proyecto
```

Las carpetas locales y generadas aparecen al instalar dependencias, ejecutar o compilar. No todas forman parte del repositorio de GitHub.

### `server/`: reglas y datos

- **`app.py`:** registra los endpoints `/api`, limita el tamaño de las peticiones, configura cabeceras HTTP y sirve la interfaz. Cada operación valida los permisos antes de modificar datos.
- **`core.py`:** reúne operaciones compartidas: abrir una transacción, inicializar tablas, comprobar sesiones, calcular hashes, consultar publicaciones y procesar fotos. También incorpora las columnas de imágenes que necesitan las instalaciones anteriores.
- **`models.py`:** define los campos aceptados en cada petición. Impide valores fuera de rango, campos desconocidos y formularios académicos incompletos.
- **`postgres.py`:** adapta las sentencias utilizadas por el servidor a PostgreSQL. Traduce parámetros y algunas funciones de SQLite, normaliza los resultados y administra conexiones reutilizables. Es un adaptador específico de este proyecto, no un traductor SQL general.
- **`mail.py`:** obtiene un token de acceso OAuth y envía el correo de recuperación mediante HTTPS.
- **`manage.py`:** agrupa los comandos para inicializar la base, cargar muestras, crear un administrador y restablecer los datos de usuarios.
- **`schema.sql` y `schema.postgres.sql`:** describen tablas, restricciones e índices para cada motor. Ambos representan el mismo dominio, con las diferencias de tipos y sintaxis de cada base de datos.
- **`__init__.py`:** permite tratar `server` como un paquete Python. Puede estar vacío: su función es estructural.

### `web/`: presentación compartida

`index.html` aporta la cabecera, el área principal, la navegación, los mensajes y el diálogo reutilizable. `app.js` rellena esos espacios según la ruta indicada después de `#`, por ejemplo `#catalog` o `#detail/12`. Este mecanismo cambia de vista sin volver a solicitar el documento HTML completo.

`style.css` agrupa colores, distribución, componentes, estados de formulario, animaciones y reglas para diferentes tamaños de pantalla. Los temas por universidad se aplican mediante variables CSS.

`assets/` contiene el logotipo original, su versión WebP y seis fotografías utilizadas en las muestras y pruebas. Las fotos subidas por usuarios se almacenan en la base de datos, no en esta carpeta.

### `android/`: integración con Android

`MainActivity.java` configura el WebView, conserva su historial, ajusta el contenido a las barras del sistema y conecta el selector de imágenes. La navegación interna se limita al origen configurado; los enlaces de WhatsApp se delegan al sistema.

La ruta `java/co/emprendeu/mobile/` corresponde al paquete Java `co.emprendeu.mobile`. Esa jerarquía identifica el espacio de nombres de la aplicación, no una división en pantallas.

`src/main/` contiene los recursos compartidos por las compilaciones. `src/debug/` añade la configuración que permite probar con el servidor HTTP del emulador. Los archivos de `res/mipmap-*` son tamaños del mismo icono para distintas densidades de pantalla. `mipmap-anydpi-v26/` define el icono adaptable.

El Gradle Wrapper permite utilizar la versión de Gradle indicada en el proyecto. `gradle-wrapper.jar` es una herramienta del wrapper, no el APK ni código del negocio.

### `ios/`: integración con iOS

`App.swift` define la entrada de SwiftUI y adapta `WKWebView` para mostrar el directorio. Su coordinador controla la navegación, los errores de carga y la apertura externa de WhatsApp.

`project.yml` declara el identificador de la aplicación, la versión mínima de iOS y las propiedades con las que XcodeGen genera el proyecto de Xcode. La compilación y la firma se realizan con las herramientas de Apple en macOS.

### `scripts/` y `tests/`

Dejé las herramientas de preparación en `scripts/` para que no se ejecuten como parte del servidor. `build_logo.py` toma la imagen original, recorta el espacio sobrante y crea las versiones utilizadas por la web y Android.

Las pruebas están en `tests/` para mantener separado el código que comprueba el comportamiento del que atiende a los usuarios. Las pruebas del servidor usan bases aisladas y varias sesiones para representar compradores, vendedores y visitantes. El envío de correo se simula.

### Archivos de la raíz

| Archivo | Responsabilidad |
|---|---|
| `run.py` | Interpreta `--demo` y `--port`, y arranca Uvicorn para desarrollo |
| `requirements.txt` | Declara las bibliotecas necesarias para ejecutar el servidor |
| `requirements-test.txt` | Declara las bibliotecas necesarias para las comprobaciones |
| `.python-version` | Indica la versión de Python esperada |
| `.env.example` | Documenta los nombres de las variables de entorno |
| `.env` | Guarda los valores privados de una instalación local |
| `.gitignore` | Excluye secretos, cachés, bases locales y resultados de compilación |
| `render.yaml` | Define el servicio, el comando de inicio y las variables de Render |
| `CONFIGURACION.md` | Describe la puesta en marcha de Supabase, Render, Gmail y Android |

## Por qué aparecen `__pycache__`, `.pyc` y otros archivos generados

Python transforma los módulos `.py` en bytecode antes de ejecutarlos. Cuando puede guardar ese resultado, crea archivos `.pyc` dentro de `__pycache__/`. Esto evita repetir parte del trabajo de compilación en futuras cargas del módulo. Python comprueba si la caché sigue siendo válida; el código fuente continúa siendo el archivo `.py`.

Puede aparecer una carpeta `__pycache__` en cada ubicación que contenga módulos importados. Además, distintas versiones de Python pueden generar distintos archivos para un mismo módulo, como `core.cpython-312.pyc`. No son copias que haya que editar ni archivos creados manualmente.

| Carpeta o archivo | Quién lo genera | Qué contiene | Tratamiento en este proyecto |
|---|---|---|---|
| `__pycache__/`, `*.pyc` | Python | Bytecode de módulos importados | Se regenera y se excluye de Git |
| `.venv/` | `python -m venv` y `pip` | Intérprete del entorno, ejecutables y bibliotecas instaladas | Se recrea con las dependencias declaradas |
| `.venv/Lib/site-packages/` | `pip` | Código de FastAPI, Pydantic, Pillow y sus dependencias | No es código propio de Emprende U |
| `android/.gradle/` | Gradle | Cachés, índices y estado de tareas | Se regenera durante la compilación |
| `android/app/build/` | Gradle y Android SDK | Código generado, recursos procesados, intermediarios y APK | Se excluye de Git; el APK se obtiene de `outputs/` |
| `DerivedData/` | Xcode | Resultados e intermediarios de compilación iOS | Se regenera en el entorno de compilación |
| `.vscode/` | Visual Studio Code | Preferencias de desarrollo locales | No es necesaria para ejecutar la aplicación |
| `data/` | La aplicación en modo SQLite | Base local y posibles archivos auxiliares de SQLite | Contiene datos, no una caché prescindible |
| `.git/` | Git | Historial, referencias, índice y configuración del repositorio | Necesaria para conservar el repositorio local |

Los archivos `-wal` y `-shm` que pueden acompañar a SQLite forman parte de su funcionamiento transaccional. No deben tratarse como cachés de Python ni borrarse mientras la base esté en uso.

## Para qué sirven los `import`

Un `import` permite reutilizar código de otro módulo. No descarga una biblioteca: la instalación se realiza con `pip`; la importación utiliza lo que ya está disponible en el entorno de Python.

En el servidor hay tres grupos:

1. **Biblioteca estándar:** `os`, `hashlib`, `sqlite3`, `pathlib`, `io`, `secrets` o `argparse`. Vienen con Python y cubren entorno, archivos, criptografía, memoria y comandos.
2. **Bibliotecas externas:** `fastapi`, `pydantic`, `PIL`, `psycopg`, `psycopg_pool` y `dotenv`. Se instalan a partir de `requirements.txt`. Algunos nombres de instalación e importación difieren: Pillow se importa como `PIL` y python-dotenv como `dotenv`.
3. **Módulos del proyecto:** `from .core import db` o `from .models import Offer`. El punto indica una importación relativa al paquete `server`.

Por ejemplo, `from .core import db` permite que las rutas reutilicen la misma gestión de conexiones y transacciones. Así no se repite esa lógica en cada endpoint. Ejecutar `python -m server.manage admin` mantiene el contexto del paquete y permite resolver esas importaciones relativas.

Python normalmente carga un módulo una vez por proceso y conserva su referencia en `sys.modules`. Varios archivos pueden importar `db` sin crear una copia independiente de su código en cada petición. El pool se importa dentro de `db()` para consultar la instancia que está activa en ese momento.

En Java, los `import` permiten referirse a clases del SDK sin escribir siempre su nombre completo. En Swift, `import SwiftUI` y `import WebKit` incorporan los módulos usados por la interfaz nativa. Los scripts `.mjs` de pruebas importan módulos de Node.js; la interfaz `web/app.js` funciona como un script del navegador sin dependencias npm.

## Ejecución local

Requisito: Python 3.12. Desde la raíz del proyecto, en PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
python run.py --demo
```

El archivo `.env` se crea a partir de la plantilla en la primera instalación; si ya existe, se conservan sus valores. En macOS o Linux el entorno se activa con `source .venv/bin/activate`.

La interfaz queda disponible en **http://127.0.0.1:8000**. `--demo` agrega seis publicaciones ficticias sin duplicarlas. Las cuentas de muestra no permiten iniciar sesión. `python run.py` inicia sin agregar muestras; no borra datos existentes.

Si `DATABASE_URL` no está definida, el servidor utiliza SQLite en `data/emprende.sqlite3`. Si está definida, utiliza PostgreSQL incluso al ejecutar desde el computador. `EU_DATABASE` permite elegir otra ruta SQLite.

### Comandos de administración

```bash
python -m server.manage init
python -m server.manage demo
python -m server.manage admin
```

`init` crea las tablas y los datos básicos. `demo` incorpora las muestras. `admin` solicita los datos de una cuenta administradora sin mostrar la contraseña mientras se escribe.

El comando `python -m server.manage reset-users` elimina usuarios y sus datos relacionados de la base configurada, conservando las universidades. Es una operación manual de restablecimiento y no se ejecuta durante el arranque normal.

## Configuración y despliegue

La guía detallada está en [CONFIGURACION.md](CONFIGURACION.md). El servicio de Render ejecuta FastAPI y PostgreSQL en Supabase conserva cuentas, publicaciones e imágenes.

| Variable | Uso |
|---|---|
| `DATABASE_URL` | URI PostgreSQL del servidor, con SSL según la configuración del proveedor |
| `EU_DATABASE` | Ruta alternativa de SQLite para desarrollo |
| `EU_PUBLIC_ORIGIN` | URL pública HTTPS para enlaces de recuperación |
| `EU_OPERATOR` | Nombre del responsable mostrado en los textos legales |
| `EU_PRIVACY_EMAIL` | Correo de contacto mostrado en la política de privacidad |
| `GMAIL_CLIENT_ID` | Identificador del cliente OAuth de Google |
| `GMAIL_CLIENT_SECRET` | Secreto del cliente OAuth |
| `GMAIL_REFRESH_TOKEN` | Token para obtener acceso a Gmail API |
| `GMAIL_SENDER` | Cuenta remitente autorizada |
| `EU_DEV_HTTP` | Permite cookies sin HTTPS únicamente cuando vale `1`, para desarrollo local |

El esquema se inicializa al arrancar. En Render se exige `DATABASE_URL` para evitar guardar información en el disco efímero del servicio. Las credenciales permanecen en el servidor o en `.env`, que está excluido de Git.

El comando del servicio es:

```bash
python -m uvicorn server.app:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"
```

La configuración de proxy corresponde al despliegue detrás del proxy de Render; un despliegue propio debe definir qué proxies son de confianza. El plan gratuito puede suspender el servicio por inactividad, por lo que el primer acceso puede tardar más. La disponibilidad también depende del estado y las cuotas de la base de datos.

## Clientes móviles

### Android

El proyecto utiliza Java 17, Gradle 8.9, Android Gradle Plugin 8.7.3 y SDK 35. Admite Android 8 o posterior. El origen del servidor se incorpora en `BuildConfig.ORIGIN` durante la compilación.

Desde `android/`, en Windows:

```powershell
.\gradlew.bat -PeuOrigin=https://TU-DOMINIO assembleDebug
```

El APK de prueba se genera en:

```text
android/app/build/outputs/apk/debug/app-debug.apk
```

Puede copiarse al teléfono e instalarse desde Archivos autorizando esa fuente, o instalarse con ADB y depuración USB:

```bash
adb install -r android/app/build/outputs/apk/debug/app-debug.apk
```

Para el emulador, con el servidor local iniciado, el origen de prueba es `http://10.0.2.2:8000`. Las compilaciones release requieren HTTPS. La distribución de producción necesita configurar su firma; el APK debug usa la firma de depuración.

Los cambios en Python, HTML, CSS o JavaScript se reciben desde el servidor al abrir la aplicación. Hace falta una nueva compilación si cambia el origen o el código y los recursos nativos. Una actualización instalable sobre la anterior debe conservar el identificador y una firma compatible.

### iOS

El cliente tiene iOS 16 como versión mínima. Antes de compilar se configura el origen HTTPS en `DirectoryView.origin`, dentro de `ios/EmprendeU/App.swift`.

En macOS con Xcode y XcodeGen:

```bash
cd ios
xcodegen generate
open EmprendeU.xcodeproj
```

En Xcode se seleccionan el destino, el equipo de firma y el identificador de la aplicación. El proyecto contiene el código fuente del cliente; la instalación en dispositivos y la distribución requieren la firma correspondiente de Apple.

## Datos, permisos y seguridad

Las tablas principales representan universidades, usuarios, sesiones, publicaciones, favoritos, reseñas, reportes y avisos. `attempts` controla los intentos de autenticación y `password_resets` conserva los hashes de los tokens de recuperación.

- Las contraseñas se guardan con scrypt y una sal aleatoria por cuenta.
- Las sesiones usan tokens aleatorios. En la base se guarda su hash y en el cliente una cookie HttpOnly, SameSite=Strict y Secure fuera del modo de desarrollo HTTP.
- La sesión caduca a los siete días; cerrar sesión revoca el token del servidor.
- Recuperar la contraseña consume el enlace y revoca las sesiones anteriores.
- El servidor comprueba el rol y la propiedad de cada recurso antes de permitir modificaciones.
- Las consultas enlazan los valores como parámetros en lugar de concatenar entradas del usuario al SQL.
- Las escrituras exigen una cabecera propia y las peticiones tienen un límite de tamaño.
- Las fotos se decodifican, validan y vuelven a codificar en WebP antes de persistirlas.
- Las publicaciones pausadas u ocultas no son accesibles públicamente, incluidas sus imágenes.
- Las tablas de PostgreSQL habilitan RLS sin políticas públicas para acceso directo desde el navegador.

Las fotos y miniaturas están en la misma base de datos que las publicaciones. Un respaldo de PostgreSQL debe incluirlas. En SQLite, `data/` contiene información persistente y debe conservarse cuando se quiera mantener la instalación local.

### Ejemplo: un aviso de reposición

El vendedor envía `PATCH /api/listings/{id}` con `{"field":"stock","value":true}`. El servidor verifica que sea el dueño y consulta el estado anterior dentro de una transacción. Si la publicación estaba agotada y es visible, crea un aviso para cada usuario que la tenga en favoritos. Repetir la misma actualización no genera otra reposición si ya estaba disponible.

Los avisos se consultan al abrir la bandeja de la aplicación. No son notificaciones push del sistema operativo.

## Rendimiento

- **Conexiones:** el servicio reutiliza un pool de una a cinco conexiones PostgreSQL por proceso, en lugar de abrir una conexión nueva para cada petición.
- **Compresión:** las respuestas elegibles de al menos 500 bytes pasan por gzip cuando el cliente lo acepta.
- **Archivos estáticos:** el HTML incorpora una versión calculada desde el contenido de JavaScript y CSS. Las URLs versionadas permiten caché larga y cambian cuando cambia el archivo.
- **Miniaturas:** las tarjetas utilizan WebP de hasta 480 px. El detalle y la publicación destacada conservan la imagen grande.
- **Publicaciones existentes:** la columna de miniaturas se incorpora al inicializar la base. La miniatura de una foto antigua se genera y guarda al primer acceso.
- **Caché de imágenes:** ETag y caché privada con revalidación evitan reenviar una imagen sin cambios, comprobando antes sus permisos de acceso.
- **Carga inicial:** el catálogo y los datos iniciales se solicitan en paralelo. Estos últimos se reutilizan en memoria durante 30 segundos y se invalidan tras escrituras o errores de sesión.
- **Carga progresiva:** el catálogo usa paginación y las tarjetas solicitan sus imágenes con carga diferida.

Estas medidas reducen consultas repetidas y transferencia de datos. El tiempo observado depende de la red, del volumen de información y del estado del hosting; la suspensión del servicio gratuito sigue afectando al primer acceso.

## Pruebas

Desde la raíz, con el entorno Python activado:

```bash
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
node --check web/app.js
node tests/performance_frontend.mjs
node tests/browser_security.mjs
```

`test_directory.py` recorre rutas reales de FastAPI y comprueba permisos, sesiones, filtros, fotos, favoritos, reposiciones, moderación, recuperación de contraseña, miniaturas, caché y compresión. `test_security.py` cubre límites concurrentes, verificación, revocación de sesiones, segundo factor, papelera, borradores, idempotencia y migración de bases anteriores. Por defecto se crea una base SQLite temporal para cada caso. El envío de correo se simula.

`browser_security.mjs` levanta un servidor aislado con `browser_server.py` y ejecuta formularios reales en Edge sin interfaz gráfica: comprueba validación únicamente al enviar, datos conservados ante errores de red, borradores, navegación con cambios pendientes, papelera, sesiones y segundo factor. En Windows utiliza Edge y `.venv/Scripts/python.exe`; puedes indicar otras rutas con `EU_BROWSER` y `EU_PYTHON`. Los datos y el perfil de navegador son temporales; no usa la base ni las credenciales de correo de tu instalación.

Para ejecutar las pruebas Python contra PostgreSQL se define `EU_TEST_POSTGRES` con una URI de pruebas. Cada caso crea un esquema temporal `test_<uuid>` y lo elimina al terminar; la cuenta necesita permiso para crear esquemas. Esa ejecución comprueba las rutas y el adaptador, pero no constituye una prueba de carga del pool del servicio.

`performance_frontend.mjs` utiliza una red y un documento simulados para comprobar reutilización, vencimiento e invalidación de los datos iniciales, además del inicio paralelo de las peticiones. No necesita cuentas reales ni dependencias npm.

`android_smoke.mjs` requiere Node.js 22 o posterior y un APK debug conectado al servidor local. A través de Chrome DevTools Protocol comprueba navegación, formularios y disposición en pantalla. Si defines `EU_SMOKE_EMAIL` con un buzón de prueba propio aún no registrado y tienes Gmail configurado, también crea esa cuenta y comprueba el registro y el cierre de sesión confirmado; imprime el correo para eliminar la cuenta después.

Para habilitar la conexión al WebView debug:

```bash
adb shell pidof co.emprendeu.mobile
adb forward tcp:9222 localabstract:webview_devtools_remote_<PID>
node tests/android_smoke.mjs
```

`<PID>` se sustituye por el identificador obtenido con el primer comando. La variable `EU_SCREENSHOTS` permite elegir una carpeta para guardar capturas del recorrido.
