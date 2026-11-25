# Terminar la configuración de Emprende U

## 1. Elegir dónde guardar los datos

Actualmente puedes trabajar en local con `data/emprende.sqlite3`. Es una base SQLite real, equivalente a un archivo `.db`, y puedes abrirla con DB Browser for SQLite. No necesita cuentas externas. Las fotos también están dentro de la base.

Para publicar en Render gratuito utiliza **PostgreSQL de Supabase**: el disco de Render no conserva un archivo SQLite entre despliegues. Supabase almacena los datos fuera de ese disco. Cambiar de motor no copia los datos locales existentes: al conectar un proyecto Supabase nuevo comenzarás con las tres universidades y sin cuentas/publicaciones.

## 2. Crear y conectar Supabase

1. Entra en https://supabase.com/dashboard y crea una organización/proyecto del plan Free.
2. Elige una región próxima al servidor y establece una contraseña de base de datos. Espera a que termine de crearse el proyecto.
3. Abre **Connect** y selecciona **Session pooler**, normalmente en el puerto **5432**, para disponer de conexión IPv4.
4. Copia la URI PostgreSQL. El usuario suele ser `postgres.<referencia-del-proyecto>`. Sustituye el marcador de contraseña por la contraseña que acabas de establecer. Si incluye caracteres especiales, codifícalos como componente de URL.
5. Añade `?sslmode=require` al final; si ya contiene parámetros, utiliza `&sslmode=require`.

Ejemplo orientativo: utiliza el host exacto que indique tu panel.

```dotenv
DATABASE_URL=postgresql://postgres.REFERENCIA:CONTRASENA_CODIFICADA@HOST_DEL_POOLER:5432/postgres?sslmode=require
```

La app conecta directamente con PostgreSQL desde Python. No necesita la clave `anon`, la clave `service_role`, Supabase Auth ni un bucket de Storage para el funcionamiento actual.

## 3. Configurar y probar en tu computador

Desde PowerShell, en la carpeta del proyecto:

```powershell
# Solo si todavía no existe .env:
Copy-Item .env.example .env
```

Edita `.env` y completa:

```dotenv
DATABASE_URL=URI_COPIADA_DE_SUPABASE
EU_OPERATOR=Nombre de la persona o entidad responsable
EU_PRIVACY_EMAIL=correo-que-revisas@example.com
EU_PUBLIC_ORIGIN=http://127.0.0.1:8000
```

Puedes dejar `EU_DATABASE` vacío. `DATABASE_URL` tiene prioridad. Para seguir exclusivamente en SQLite, deja también `DATABASE_URL` vacío.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m server.manage init
.\.venv\Scripts\python.exe run.py
```

Si ya había un servidor ejecutándose, detenlo con Ctrl+C antes de volver a arrancarlo: los cambios de `.env` requieren reinicio. Abre http://127.0.0.1:8000 y comprueba las tres universidades.

En **Table Editor** de Supabase deben aparecer `universities`, `users`, `listings`, `sessions`, `favorites`, `reviews`, `reports`, `notices`, `attempts` y `password_resets`. Se habilita RLS sin políticas públicas; no lo desactives para que funcione la app: el acceso se realiza por FastAPI con la conexión del servidor.

Prueba de persistencia: registra una cuenta, crea una publicación con foto, reinicia Python y comprueba que ambas siguen existiendo. No ejecutes `reset-users`: eliminaría esos datos.

## 4. Publicar el servidor en Render

1. Sube el código actualizado a tu repositorio de GitHub. `.env` y `data/` están excluidos por `.gitignore`.
2. En Render elige **New → Blueprint**, conecta el repositorio y utiliza `render.yaml`. Si ya tienes el servicio, actualiza ese mismo servicio y sus variables.
3. Configura `DATABASE_URL`, `EU_OPERATOR` y `EU_PRIVACY_EMAIL` con los valores anteriores.
4. Define `EU_PUBLIC_ORIGIN=https://NOMBRE-REAL.onrender.com`, usando el dominio asignado por Render, sin rutas ni `/#...`.
5. Deja `EU_DEV_HTTP` sin definir o vacío. En producción no debe valer `1`.
6. Las variables `GMAIL_*` pueden quedar vacías hasta completar el paso siguiente. La recuperación mostrará que aún no está configurada.
7. Despliega. Al arrancar se crean las tablas automáticamente; no necesitas la consola Shell de Render. Revisa **Logs** si falla el inicio.
8. Abre la URL HTTPS, registra una cuenta y publica una foto. Haz un nuevo despliegue y comprueba que todo permanece.

Render sirve FastAPI como **Web Service dinámico**. Supabase conserva los datos. Los planes gratuitos pueden dormir o pausar servicios por inactividad y tienen cuotas: consulta https://render.com/docs/free y https://supabase.com/pricing.

## 5. Activar recuperación de contraseña por Gmail

La implementación usa **Gmail API por HTTPS y OAuth 2.0**, no SMTP ni la contraseña normal de Gmail.

1. En https://console.cloud.google.com crea o selecciona un proyecto.
2. En **APIs y servicios → Biblioteca**, habilita **Gmail API**.
3. En **Google Auth Platform / Pantalla de consentimiento OAuth**, configura nombre de la app y correos de contacto. Si tu aplicación es externa y está en pruebas, añade como usuario de prueba la cuenta Gmail que enviará los mensajes.
4. Crea un **ID de cliente OAuth → Aplicación web**. Añade este URI de redirección autorizado: `https://developers.google.com/oauthplayground`.
5. Abre https://developers.google.com/oauthplayground. En el engranaje activa **Use your own OAuth credentials** e introduce el Client ID y Client secret. Utiliza acceso **Offline** para obtener un refresh token.
6. En **Step 1**, introduce el alcance `https://www.googleapis.com/auth/gmail.send` y pulsa **Authorize APIs**. Autoriza con la cuenta Gmail emisora.
7. En **Step 2**, pulsa **Exchange authorization code for tokens** y copia el **Refresh token**. No uses el Access token como configuración permanente: caduca.
8. En Render → **Environment**, configura:

```dotenv
GMAIL_CLIENT_ID=ID_DEL_CLIENTE
GMAIL_CLIENT_SECRET=SECRETO_DEL_CLIENTE
GMAIL_REFRESH_TOKEN=REFRESH_TOKEN_OBTENIDO
GMAIL_SENDER=la-cuenta-que-autorizaste@gmail.com
EU_PUBLIC_ORIGIN=https://NOMBRE-REAL.onrender.com
```

9. Guarda y redespliega. Para probarlo localmente, pon también las credenciales en `.env` y reinicia Python; configura el origen al que pueda acceder quien abra el enlace.
10. Registra una cuenta con un correo que puedas consultar. Ve a **Cuenta → Olvidé mi contraseña**, solicita el enlace, revisa la bandeja y Spam, y cambia la contraseña. Comprueba que puedes entrar con la nueva y que el enlace no puede reutilizarse.

El enlace dura 30 minutos y el cambio revoca las sesiones anteriores. En modo OAuth externo de pruebas, Google suele caducar el refresh token a los siete días para este alcance. Para uso continuo, configura la publicación del consentimiento y cumple los requisitos de verificación que Google indique para tu aplicación.

## 6. Conectar el APK al dominio definitivo

El APK actual de desarrollo usa `http://10.0.2.2:8000` y depende del servidor de tu computador. Para probar desde un teléfono sin esa dependencia, compílalo con la URL de Render:

```powershell
cd android
.\gradlew.bat -PeuOrigin=https://NOMBRE-REAL.onrender.com assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

La compilación requiere el SDK Android y Java 17 ya usados en este equipo. El APK se encuentra en `android/app/build/outputs/apk/debug/app-debug.apk`. Los siguientes cambios del frontend se cargan desde el servidor; solo recompilas si cambia el origen o el código nativo. Para publicar en Play Store faltan firma release, AAB e iconos definitivos.

## 7. Administración y comprobación final

Con `.env` apuntando a la misma base Supabase del despliegue:

```powershell
.\.venv\Scripts\python.exe -m server.manage admin
```

El comando pide nombre, correo y contraseña del administrador. Después inicia sesión desde la app.

Comprueba estos recorridos:

- Registro comprador/vendedor, inicio y cierre de sesión.
- Colores: Llanos rojo, Cooperativa menta, Santo Tomás cobalto; textos legales negros.
- Foto, creación/edición de publicación, favoritos y contacto por WhatsApp.
- Recuperación: correo real, enlace de un solo uso y nueva contraseña.
- Persistencia tras redesplegar, incluyendo las fotos.
- Textos legales con responsable y correo reales.

Para respaldar PostgreSQL usa `pg_dump` con la conexión del proyecto y conserva el respaldo fuera del servidor de Render. Incluye las fotos, porque se almacenan dentro de la base.

### Si algo falla

| Síntoma | Qué revisar |
|---|---|
| `password authentication failed` | Usuario completo del pooler, contraseña de PostgreSQL y codificación URL. |
| Error de red al conectar Supabase | Proyecto activo, host correcto y **Session pooler** IPv4. |
| No aparecen datos locales en Supabase | Son bases independientes; no hay migración automática. |
| Recuperación aún no configurada | Completar las cuatro variables `GMAIL_*` y `EU_PUBLIC_ORIGIN`, y reiniciar. |
| No se pudo enviar el correo | Gmail API habilitada, emisor autorizado, scope `gmail.send` y refresh token vigente. |
| El enlace abre el dominio equivocado | Corregir `EU_PUBLIC_ORIGIN` y solicitar un enlace nuevo. |
| APK sin conexión fuera del computador | Recompilar con el dominio HTTPS público, no `10.0.2.2`. |
