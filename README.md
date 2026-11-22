# Emprende U

Directorio móvil de emprendimientos universitarios. Desde el catálogo se puede encontrar una oferta, consultar el perfil del emprendimiento y abrir WhatsApp para acordar la compra. Las tutorías y los trabajos universitarios tienen materia, modalidad y tarifa. Los precios se expresan en pesos colombianos.

## Ejecutar la app en el computador

Requisitos: Python 3.12 y acceso a internet para instalar las dependencias. Desde la carpeta que contiene este README, crea el entorno y actívalo.

```bash
python -m venv .venv
```

En Windows PowerShell usa `.\.venv\Scripts\Activate.ps1`. En macOS o Linux usa `source .venv/bin/activate`. Luego ejecuta:

```bash
python -m pip install -r requirements.txt
python run.py --demo
```

Abre **http://127.0.0.1:8000**. El modo de muestra agrega seis ofertas ficticias con fotografías ilustrativas y cuentas sin acceso. Se puede repetir sin duplicar las publicaciones. Para empezar con una base vacía, omite `--demo` en la primera ejecución. Para conservar separadas varias instalaciones, define `EU_DATABASE` antes de iniciarlas. La universidad inicial es la Universidad de los Llanos, en Villavicencio. Administración puede añadir otras.

### Probar el recorrido completo

1. En **Cuenta → Crear una cuenta**, escoge **Vendedor**. Indica tu universidad y un WhatsApp con indicativo internacional, solo dígitos. El nombre elegido identifica tu emprendimiento en el catálogo.
2. Abre **Cuenta → Crear publicación**. Sube una foto. Si eliges **Tutorías** o **Trabajos universitarios**, completa materia, modalidad y unidad de tarifa. Desde **Mis publicaciones** abre la ficha para editar, pausar, eliminar o cambiar el stock con un toque.
3. En otro navegador o sesión privada crea una cuenta de comprador. Filtra por universidad, busca la oferta y guárdala en favoritos. El botón de contacto abre WhatsApp para el número del vendedor. Las muestras ficticias no incluyen números reales.
4. Desde la cuenta del vendedor marca la oferta como agotada y repón el stock. El comprador verá el aviso al abrir la campana. Son notificaciones dentro de la aplicación, consultadas al abrir la bandeja. No se utilizan servicios push.
5. Para probar la moderación, crea un administrador local con `python -m server.manage admin`. Inicia sesión con esa cuenta en otra sesión. Reporta una publicación como comprador y resuelve el reporte en **Cuenta → Administración**.

## Cómo funciona el código

| Componente | Punto de entrada | Responsabilidad |
|---|---|---|
| Servidor Python | `server/app.py` | Sirve la interfaz y la API del mismo origen. Valida sesiones, permisos y propiedad. Gestiona ofertas, filtros, moderación, reseñas y reposiciones. |
| Validación | `server/models.py` | Define los datos aceptados por cada operación. Rechaza campos extra, categorías inválidas y servicios académicos incompletos. |
| Persistencia y seguridad | `server/core.py`, `server/schema.sql` | Abre una conexión SQLite por operación, activa claves foráneas, verifica contraseñas, comprueba acceso y normaliza las imágenes. |
| Operación local | `server/manage.py`, `run.py` | Inicializa tablas, crea el primer administrador, carga ejemplos opcionales y arranca el servidor de desarrollo. |
| Interfaz compartida | `web/index.html`, `web/app.js`, `web/style.css` | HTML accesible, navegación por vistas, formularios, filtros, estados de carga y movimiento. JavaScript gestiona interacción, redimensionado previo de fotos y llamadas a la API. |
| Android | `android/app/src/main/java/co/emprendeu/mobile/MainActivity.java` | WebView de Android, selector de imágenes del sistema, historial, reintento y apertura externa de WhatsApp. |
| iOS | `ios/EmprendeU/App.swift`, `ios/project.yml` | Cliente SwiftUI con WKWebView, gestos de navegación, acceso al selector de fotos y apertura externa de WhatsApp. |
| Pruebas | `tests/test_directory.py` | Recorre las rutas reales de FastAPI con varias sesiones y una base temporal aislada. |

**Ejemplo de una reposición.** El botón de disponibilidad envía `PATCH /api/listings/{id}` con `{"field":"stock","value":true}`. Python lee la identidad desde la sesión, verifica la propiedad, bloquea la transacción de escritura y compara el stock anterior. Si una oferta visible pasa de agotada a disponible, inserta un aviso por cada favorito. Un reintento con el mismo valor no duplica avisos. SQLite confirma ambos cambios en una transacción.

**Ejemplo de permisos.** El catálogo devuelve nombre público, universidad, categoría y campos de la oferta. El teléfono se obtiene por una ruta separada, `GET /api/listings/{id}/contact`, que exige sesión. Una publicación pausada u oculta queda excluida de la búsqueda pública, incluso para quien conserve el enlace a su foto.

### Correspondencia con la idea 3 del PDF

| Requisito | Dónde probarlo |
|---|---|
| EU-01, EU-02 · Cuenta y universidad | Cuenta → Crear cuenta / Iniciar sesión |
| EU-03 · Foto, categoría, precio y descripción | Cuenta de vendedor → Crear publicación |
| EU-04 · Tutorías y trabajos universitarios | Académico y formulario condicional de publicación |
| EU-05, EU-08 · Stock y gestión propia | Mis publicaciones → ficha → disponibilidad, editar, pausar o eliminar |
| EU-06 · WhatsApp privado | Ficha → Escribir por WhatsApp |
| EU-07, EU-09 · Búsqueda y filtros | Explorar → búsqueda, categorías y botón de filtros |
| EU-10 · Perfil de emprendimiento | Ficha → nombre del emprendimiento → publicaciones y reseñas |
| EU-11 · Reporte y moderación | Ficha → Reportar / Cuenta administrativa → Administración |
| EU-12 · Varias universidades | Administración → Agregar universidad / Explorar → filtros |
| EU-13 · Favoritos y reseñas | Ficha → Guardar en favoritos / Perfil → Escribir reseña |
| EU-14 · Reposición | Campana o Cuenta → Avisos de disponibilidad |

## Preparar el servidor para teléfonos

Ambos clientes muestran el mismo frontend desde **un origen HTTPS de confianza**. Requieren conexión al servidor. Los cambios de catálogo, cuentas y fotos se comparten entre plataformas. Solo la navegación y la integración con el dispositivo están en Swift y Java. La lógica de negocio sigue en Python.

El origen se compila dentro de cada cliente. Mientras sea una URL fija, como la de Render, el APK se compila una sola vez y deja de caducar.

En un host con almacenamiento persistente, instala las dependencias y configura las variables con el gestor de procesos del servidor. Arranca Python y configura un proxy HTTPS con certificado válido hacia el puerto local. Este ejemplo escucha en el loopback del servidor:

```bash
python -m server.manage init
python -m uvicorn server.app:app --host 127.0.0.1 --port 8000
```

| Variable | Uso |
|---|---|
| `EU_DATABASE` | Ruta privada del archivo SQLite. Por defecto, `data/emprende.sqlite3`. Mantener directorio, diario y copias de seguridad fuera del directorio web. |
| `EU_OPERATOR` | Nombre público del responsable, mostrado en los textos legales. |
| `EU_PRIVACY_EMAIL` | Correo público para solicitudes de privacidad. |
| `EU_DEV_HTTP` | Solo el valor `1` permite cookies de sesión por HTTP para desarrollo. `run.py` lo habilita únicamente al escuchar en loopback. En producción dejar sin definir. |

El proyecto no requiere API keys. Las dos variables legales son datos públicos por diseño. Configura secretos de infraestructura fuera del repositorio. Limita el acceso al archivo SQLite a la cuenta del proceso. Para respaldar una base en uso utiliza la API de copia en línea de SQLite e incluye las fotos, que se almacenan en la propia base. El esquema inicial se crea automáticamente. Para ampliaciones futuras hay que versionar las migraciones. Esta configuración está orientada a una instancia de servidor con disco persistente.

### Android

Necesitas Android SDK 35, Java 17 y Gradle 8.9. El proyecto usa Android Gradle Plugin 8.7.3 y admite Android 8 o superior. En `android/` ejecuta, sustituyendo el dominio por tu servidor HTTPS (en Windows usa `gradlew.bat`):

```bash
./gradlew -PeuOrigin=https://TU-DOMINIO assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

También puedes importar `android/` en Android Studio con Gradle 8.9 local y definir `euOrigin` en las propiedades locales de Gradle. Para generar AAB de distribución, configura tu firma en el entorno privado de compilación. La app permite la navegación interna al origen configurado y deriva `wa.me` al sistema. El selector de documentos permite subir imágenes sin solicitar acceso general al almacenamiento.

### Instalar el APK en tu teléfono

El archivo que se copia es `android/app/build/outputs/apk/debug/app-debug.apk`, de unos 10 KB. El mismo APK sirve para el emulador y para un teléfono con Android 8 o superior: no tiene librerías nativas ni variantes por arquitectura.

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

### Desplegar en Render

El APK guarda el origen HTTPS en `BuildConfig.ORIGIN`. Para que el primer APK siga funcionando sin reinstalarlo, el servidor debe vivir en una URL fija. `render.yaml` define ese servicio.

1. Publica el repositorio en GitHub. En la carpeta del proyecto: `git init`, `git add .` y `git commit -m "Emprende U"`. Crea el repositorio remoto y ejecuta `git push`. `.venv/` y `data/` ya están ignorados.
2. En Render elige **New → Blueprint**, conecta el repositorio y aplica `render.yaml`. El servicio queda en `https://<nombre>.onrender.com`. Si ese nombre ya está ocupado, cámbialo en `render.yaml` antes de aplicar.
3. Cuando Render lo solicite, completa `EU_OPERATOR` y `EU_PRIVACY_EMAIL`. No definas `EU_DEV_HTTP`: en producción la cookie debe viajar solo por HTTPS.
4. Para cargar las seis publicaciones de muestra, abre la **Shell** del servicio y ejecuta `python -m server.manage demo`.
5. Compila el APK una sola vez con esa URL desde `android/`: `./gradlew -PeuOrigin=https://<nombre>.onrender.com assembleDebug` (en Windows, `gradlew.bat`). A partir de ahí, el mismo archivo sigue funcionando aunque reinicies el servidor o el computador.

El plan gratuito tiene dos límites. El servicio se suspende tras quince minutos sin tráfico, así que la primera visita puede tardar hasta un minuto. Y el disco es efímero: cuentas, publicaciones y fotos se pierden en cada reinicio o despliegue. Para conservarlas, cambia el plan a Starter y añade un disco de 1 GB montado en `/opt/render/project/src/data`; la ruta por defecto de SQLite ya apunta ahí y no hay que cambiar variables. `render.yaml` deja ese bloque preparado como comentario.

### iOS

En macOS instala Xcode con un simulador iOS 16 o posterior y XcodeGen (`brew install xcodegen`). En `ios/EmprendeU/App.swift` sustituye el valor de `DirectoryView.origin` por el origen HTTPS público del servidor. Luego:

```bash
cd ios
xcodegen generate
open EmprendeU.xcodeproj
```

Selecciona **EmprendeU**, un simulador y **Run**. Para un iPhone físico, establece tu **Team** y un **Bundle Identifier** propio en Signing & Capabilities. El host de ejemplo es intencional y debe reemplazarse en ambos clientes. Para publicar, añade los iconos definitivos, la firma correspondiente y prueba selección de fotos, WhatsApp, regreso, inicio de sesión y recuperación tras perder conexión en dispositivos reales.

## Identidad visual y animación

El catálogo utiliza dos columnas en teléfonos, tres a partir de 680 px y cuatro a partir de 920 px. El panel principal destaca la publicación más reciente. La fotografía aporta color sobre una interfaz neutra. La tipografía solicita Inter y dispone de una alternativa de sistema si el dispositivo carece de ella.

**Tu logo.** En `web/index.html`, reemplaza el contenido de `.brand-slot` (monograma provisional «u.») por `<img src="/static/assets/logo.svg" width="32" height="32" alt="">` y guarda el archivo en `web/assets/`. El nombre accesible del enlace ya identifica la marca. Ajusta el fondo del espacio en `web/style.css` si tu logo es transparente.

**Movimiento.** La publicación destacada aparece en una secuencia breve. Las fichas tienen entrada suave, la foto responde al puntero y los controles reaccionan al tacto. Los skeletons acompañan las consultas y los botones muestran un indicador circular mientras se ejecuta una acción. La preferencia del sistema de reducir movimiento suprime los desplazamientos y los bucles. Las variables de color y la curva de movimiento están al inicio de la hoja de estilos.

## Seguridad, términos y privacidad

Las contraseñas se almacenan como hashes scrypt con sal aleatoria por cuenta (`N=32768, r=8, p=3`). El servidor compara los hashes en tiempo constante. Las sesiones usan tokens opacos aleatorios, de los que se guarda solo el hash. Caducan en siete días y se revocan al cerrar sesión. El cliente utiliza una cookie HttpOnly, SameSite=Strict y Secure por defecto.

La API comprueba el rol y la propiedad antes de permitir cambios. Las consultas con datos de usuario enlazan parámetros de SQLite. La selección de campos para cambiar disponibilidad o pausa usa sentencias predefinidas. Las escrituras requieren una cabecera propia y no se habilitan permisos CORS entre orígenes. Los intentos de autenticación se limitan por dirección de conexión y correo. Detrás de un proxy configura solo las direcciones de proxy de confianza.

Las fotos se validan, se redimensionan y se vuelven a codificar en WebP antes de guardarse. Se limita el tamaño de las peticiones y se escapan los textos de usuarios al insertar contenido en la interfaz. El directorio público del servidor es únicamente `web/`.

En **Cuenta** y en **Registro** se puede consultar tanto **Términos y condiciones** como **Política de privacidad**. El registro exige aceptación y conserva la versión. Antes de abrir el servicio al público, completa responsable y correo, revisa que las condiciones reflejen tu operación real y establece cómo atenderás las solicitudes recibidas.

## Verificación

```bash
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
```

Los cinco escenarios de integración incluyen acceso anónimo y autenticado al contacto, propiedad entre vendedores, altas de universidades, filtros, carga de imágenes, edición y pausa, eliminación, favoritos, reposiciones idempotentes, reseñas y moderación. La ejecución de las pruebas crea sus propios datos temporales. El código JavaScript también puede revisarse con `node --check web/app.js`.

Las carpetas móviles contienen los proyectos fuente. Las compilaciones firmadas y la validación en dispositivos se realizan con el servidor HTTPS y los SDK correspondientes.

### Referencias técnicas

- [Almacenamiento de contraseñas · OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- [Parametrización de consultas · OWASP](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)
- [Compatibilidad de Android Gradle Plugin 8.7 · Android Developers](https://developer.android.com/build/releases/past-releases/agp-8-7-0-release-notes)
- [Generación del proyecto de Xcode · XcodeGen](https://github.com/yonaskolb/XcodeGen)
