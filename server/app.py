"""Entrada HTTP de Emprende U: interfaz, API y coordinación de las reglas de negocio."""
# Biblioteca estándar: configuración, tokens, vencimientos y versiones de archivos.
import os
import secrets
import time
import hashlib
from contextlib import asynccontextmanager

# FastAPI convierte parámetros y modelos en contratos HTTP; Starlette aporta middleware.
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import Headers

# Los módulos locales comparten validación, persistencia y correo sin duplicar esa lógica.
from .core import CATEGORIES, COLUMNS, JOIN, ROOT, VERSION, IntegrityError, db, digest, initialize, listing, matches, password_hash, photo, session
from .models import Avatar, Decision, Favorite, Login, Offer, Report, Review, Signup, Status, University, ForgotPassword, ResetPassword
from .mail import send_reset, mail_ready
from dotenv import load_dotenv
from .core import thumbnail
from .postgres import open_pool, close_pool
from .security import router as security_router, limited, login_succeeded, start_session, issue_verification, verified, mfa_challenge
from .publishing import router as publishing_router, purge_trash

load_dotenv(ROOT / '.env')  # El entorno del hosting tiene prioridad sobre el archivo local.

@asynccontextmanager
async def lifespan(app):
    """Prepara recursos antes de servir peticiones y los libera al detener el proceso."""
    if os.getenv("DATABASE_URL"):
        open_pool(os.environ["DATABASE_URL"])
    try:
        initialize()
        yield
    finally:
        # También libera el pool si la inicialización falla antes de llegar a yield.
        close_pool()

# La documentación automática no se publica como parte de la interfaz del directorio.
app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(security_router)
app.include_router(publishing_router)

class BodyLimit:
    """Middleware ASGI: limita escrituras antes de que se decodifique su cuerpo JSON."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        # Lecturas y conexiones que no son HTTP siguen su recorrido normal.
        if scope["type"] != "http" or scope["method"] not in ("POST","PATCH","PUT","DELETE"):
            return await self.app(scope,receive,send)
        headers = Headers(scope=scope)
        # Las escrituras del frontend incluyen esta cabecera; un formulario externo no.
        if headers.get("x-emprende-action") != "1":
            return await JSONResponse({"detail":"Origen de solicitud no permitido."},403)(scope,receive,send)
        chunks, total = [], 0
        # El cuerpo puede llegar por fragmentos: se cuenta lo recibido, no solo Content-Length.
        while True:
            message = await receive()
            if message["type"]=="http.disconnect":
                return
            chunk = message.get("body",b"")
            total += len(chunk)
            if total > 2900000:
                return await JSONResponse({"detail":"La imagen supera el límite."},413)(scope,receive,send)
            chunks.append(chunk)
            if not message.get("more_body"):
                break
        async def replay():
            # FastAPI necesita volver a leer el cuerpo que este middleware ya consumió.
            if chunks:
                value = b"".join(chunks)
                chunks.clear()
                return {"type":"http.request","body":value,"more_body":False}
            return await receive()
        await self.app(scope,replay,send)

app.add_middleware(BodyLimit)
# La compresión se negocia mediante Accept-Encoding y se omite en respuestas pequeñas.
app.add_middleware(GZipMiddleware, minimum_size=500)

# Una huella del contenido cambia la URL cuando cambia JS o CSS tras reiniciar el servicio.
ASSET_VERSIONS = {name:hashlib.sha256((ROOT/"web"/name).read_bytes()).hexdigest()[:16]
                  for name in ("app.js","style.css")}

@app.middleware("http")
async def secure_headers(request, call_next):
    # Primero se ejecuta la ruta; después se añaden reglas comunes a su respuesta.
    result = await call_next(request)
    result.headers.update({
        # La política de contenido solo permite recursos del mismo origen y previews blob.
        "X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","X-Frame-Options":"DENY",
        "Content-Security-Policy":"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
    })
    # Las rutas de imágenes pueden definir su propia caché; el resto de la API no se almacena.
    result.headers.setdefault("Cache-Control","no-store" if request.url.path.startswith("/api") else "no-cache")
    name = request.url.path.removeprefix("/static/")
    if result.status_code in (200,304) and name in ASSET_VERSIONS and request.query_params.get("v")==ASSET_VERSIONS[name]:
        # Solo una versión que coincide con el contenido actual obtiene caché inmutable.
        result.headers["Cache-Control"]="public, max-age=31536000, immutable"
    return result

@app.exception_handler(RequestValidationError)
async def invalid(request,exc):
    # No se devuelve el contenido rechazado: puede incluir contraseñas o bytes de imágenes.
    message = next((e["msg"].removeprefix("Value error, ") for e in exc.errors() if e["type"]=="value_error"),"Revisa los campos del formulario.")
    fields = list({str(e['loc'][-1]) for e in exc.errors() if e['loc'] and e['loc'][-1] != 'body'})
    return JSONResponse({"detail":message,"fields":fields},422)

def throttle(request, email):
    return limited(request,request.url.path,email)

@app.get("/api/bootstrap")
def bootstrap(request:Request):
    """Devuelve sesión opcional, filtros disponibles e información legal del despliegue."""
    with db() as c:
        return {"user":session(c,request,required=False),"categories":CATEGORIES,
                "universities":[dict(r) for r in c.execute("SELECT * FROM universities ORDER BY name")],
                "operator":os.getenv("EU_OPERATOR",""),"privacy_email":os.getenv("EU_PRIVACY_EMAIL","")}

@app.post("/api/signup",status_code=201)
def signup(data:Signup,request:Request,response:Response):
    # Pydantic ya comprobó los campos; aquí se comprueban las referencias y la unicidad.
    throttle(request,data.email)
    with db() as c:
        if not c.execute("SELECT id FROM universities WHERE id=?",(data.university,)).fetchone():
            raise HTTPException(422,"Selecciona una universidad válida.")
        try:
            uid=c.execute("""INSERT INTO users(name,email,password,role,university,phone,accepted)
                VALUES(?,?,?,?,?,?,?)""",(data.name,data.email.casefold(),password_hash(data.password),data.role,data.university,data.phone,VERSION)).lastrowid
        except IntegrityError:
            # El mismo mensaje sirve para una restricción de unicidad sin exponer el SQL.
            raise HTTPException(409,"No se pudo registrar esta cuenta.")
        issue_verification(c,{"id":uid,"email":data.email})
        start_session(c,uid,response,request)
    return {"ok":True}

@app.post("/api/login")
def login(data:Login,request:Request,response:Response):
    # Se limita el intento antes de realizar el cálculo relativamente costoso de scrypt.
    key=limited(request,"login",data.email,cap=5)
    with db() as c:
        user=c.execute("SELECT id,password,mfa_secret FROM users WHERE email=? AND demo=0",(data.email.casefold(),)).fetchone()
        # Un hash ficticio mantiene el cálculo incluso cuando el correo no está registrado.
        stored=user["password"] if user else "0"*32+"."+"0"*128
        if not matches(data.password,stored) or not user:
            raise HTTPException(401,"Correo o contraseña incorrectos.")
        result=mfa_challenge(c,user) if user["mfa_secret"] else {"ok":True}
        if not user["mfa_secret"]:
            start_session(c,user["id"],response,request)
    login_succeeded(key)
    return result

@app.post("/api/logout")
def logout(request:Request,response:Response):
    # Revoca el token en la base y ordena al navegador retirar la cookie.
    with db() as c:
        c.execute("DELETE FROM sessions WHERE token=?",(digest(request.cookies.get("eu_session","")),))
    response.delete_cookie("eu_session")
    return {"ok":True}

@app.get("/api/profile/avatar")
def profile_avatar(request:Request):
    # El avatar de la cuenta se consulta con sesión y no se guarda en la caché HTTP.
    with db() as c:
        user=session(c,request)
        row=c.execute("SELECT avatar FROM users WHERE id=?",(user["id"],)).fetchone()
        if not row or row["avatar"] is None:
            raise HTTPException(404,"Sin foto de perfil.")
        return Response(row["avatar"],media_type="image/webp",headers={"Cache-Control":"no-store"})

@app.put("/api/profile/avatar")
def update_avatar(data:Avatar,request:Request):
    # El recorte cuadrado de 512 px normaliza todas las fotos de perfil.
    with db() as c:
        user=session(c,request)
        c.execute("UPDATE users SET avatar=? WHERE id=?",(photo(data.photo,512,True),user["id"]))
    return {"ok":True}

@app.delete("/api/profile/avatar")
def remove_avatar(request:Request):
    # NULL representa la ausencia de avatar; la interfaz muestra la inicial del nombre.
    with db() as c:
        user=session(c,request)
        c.execute("UPDATE users SET avatar=NULL WHERE id=?",(user["id"],))
    return {"ok":True}

@app.post("/api/password/forgot")
def forgot_password(data:ForgotPassword, request:Request):
    # La respuesta final no confirma si existe el correo solicitado.
    throttle(request, data.email)
    if not mail_ready():
        raise HTTPException(503, "La recuperación por correo aún no está configurada. Contacta al responsable de la app.")
    with db() as c:
        user = c.execute("SELECT id FROM users WHERE email=? AND demo=0", (data.email.casefold(),)).fetchone()
        if user:
            # Se guarda un hash del token de un solo uso con vencimiento a los 30 minutos.
            token = secrets.token_urlsafe(32)
            c.execute("DELETE FROM password_resets WHERE expires<=unixepoch()")
            c.execute("INSERT INTO password_resets VALUES(?,?,?)", (digest(token), user["id"], int(time.time())+1800))
            send_reset(data.email, token)
    return {"message":"Si el correo está registrado, recibirás un enlace válido por 30 minutos. Revisa también Spam."}

@app.post("/api/password/reset")
def reset_password(data:ResetPassword, request:Request, response:Response):
    # Consumir el token y cambiar la contraseña forman parte de una sola transacción.
    throttle(request, "reset:" + digest(data.token))
    hashed = password_hash(data.password)
    with db() as c:
        # DELETE RETURNING evita que dos solicitudes reutilicen simultáneamente el mismo enlace.
        row = c.execute("DELETE FROM password_resets WHERE token=? AND expires>unixepoch() RETURNING user", (digest(data.token),)).fetchone()
        if not row:
            raise HTTPException(400, "El enlace venció o ya fue utilizado. Solicita uno nuevo.")
        c.execute("UPDATE users SET password=? WHERE id=?", (hashed,row["user"]))
        c.execute("DELETE FROM sessions WHERE user=?", (row["user"],))
        c.execute("DELETE FROM password_resets WHERE user=?", (row["user"],))
        c.execute("DELETE FROM auth_tokens WHERE user=? AND kind IN ('mfa-login','mfa-setup')",(row["user"],))
    response.delete_cookie("eu_session")
    return {"ok":True}

@app.get("/api/listings")
def catalog(request:Request,q:str="",category:str="",university:int=0,stock:bool=False,scope:str="all",seller:int=0,academic:bool=False,offset:int=0):
    """Construye filtros parametrizados y entrega una página del catálogo."""
    # Por defecto solo se muestran publicaciones visibles y no pausadas.
    where=["l.hidden=0","l.paused=0","l.deleted_at IS NULL"]
    params=[]
    with db() as c:
        purge_trash(c)
        if scope=="mine":
            # El vendedor puede ver también sus propias ofertas pausadas u ocultas.
            user=session(c,request,("vendedor",))
            where=["l.seller=?","l.deleted_at IS NULL"]
            params.append(user["id"])
        elif scope=="favorites":
            # EXISTS filtra favoritos sin multiplicar las filas del listado.
            user=session(c,request)
            where.append("EXISTS(SELECT 1 FROM favorites f WHERE f.listing=l.id AND f.user=?)")
            params.append(user["id"])
        if academic:
            where.append("l.category IN (?,?)")
            params.extend(CATEGORIES[-2:])
        for condition,value in [("u.university=?",university),("l.category=?",category),("l.seller=?",seller)]:
            if value:
                where.append(condition)
                params.append(value)
        if q.strip():
            # La búsqueda incluye título, descripción, materia y nombre del emprendimiento.
            where.append("(instr(lower(l.title || ' ' || l.description || ' ' || l.subject || ' ' || u.name),lower(?))>0)")
            params.append(q.strip()[:120])
        if stock:
            where.append("l.stock=1")
        # La fila 25 solo indica que hay otra página; se entregan como máximo 24 elementos.
        rows=c.execute("SELECT "+COLUMNS+JOIN+" WHERE "+" AND ".join(where)+" ORDER BY l.id DESC LIMIT 25 OFFSET ?",(*params,max(offset,0))).fetchall()
        return {"items":[dict(row) for row in rows[:24]],"more":len(rows)>24}

@app.get("/api/listings/{item}")
def detail(item:int,request:Request):
    # El detalle público añade el estado de favorito cuando existe una sesión válida.
    with db() as c:
        user=session(c,request,required=False)
        row=listing(c,item,user)
        uid=user["id"] if user else 0
        row["favorite"]=bool(c.execute("SELECT 1 FROM favorites WHERE listing=? AND user=?",(item,uid)).fetchone())
        return row

@app.get("/api/listings/{item}/photo")
def image(item:int,request:Request,thumb:bool=False):
    """Sirve foto o miniatura con revalidación, comprobando primero su visibilidad."""
    with db() as c:
        field="thumb" if thumb else "photo"  # Nombre controlado internamente, no texto del usuario.
        row=c.execute("SELECT seller,hidden,paused,deleted_at,"+field+" AS image FROM listings WHERE id=?",(item,)).fetchone()
        if not row or row["deleted_at"] is not None:
            raise HTTPException(404,"Publicación no disponible.")
        if row["hidden"] or row["paused"]:
            # Solo las imágenes restringidas necesitan resolver la sesión del solicitante.
            user=session(c,request,required=False)
            if not user or (user["id"]!=row["seller"] and user["role"]!="admin"):
                raise HTTPException(404,"Publicación no disponible.")
        raw=row["image"]
        if raw is None:
            # Compatibilidad con publicaciones anteriores a la incorporación de miniaturas.
            source=c.execute("SELECT photo FROM listings WHERE id=?",(item,)).fetchone()
            if not source:
                raise HTTPException(404,"Publicación no disponible.")
            original=source[0]
            raw=thumbnail(original)
            # No sobrescribe una miniatura si otra petición acaba de reemplazar la foto.
            c.execute("UPDATE listings SET thumb=? WHERE id=? AND photo=? AND thumb IS NULL",(raw,item,original))
        etag='"'+hashlib.sha256(raw).hexdigest()+'"'
        # no-cache permite almacenar, pero obliga a revalidar: una moderación se respeta enseguida.
        headers={"ETag":etag,"Cache-Control":"private, no-cache","Vary":"Cookie"}
        tags=[tag.strip().removeprefix("W/") for tag in request.headers.get("if-none-match","").split(",")]
        if etag in tags or "*" in tags:
            # 304 no lleva imagen: el cliente reutiliza los bytes que ya tiene.
            return Response(status_code=304,headers=headers)
        return Response(raw,media_type="image/webp",headers=headers)

@app.get("/api/listings/{item}/contact")
def contact(item:int,request:Request):
    # El teléfono se entrega por separado para que no aparezca en el catálogo anónimo.
    with db() as c:
        user=session(c,request)
        row=listing(c,item,user)
        if row["demo"]:
            raise HTTPException(409,"Esta muestra no tiene un número de WhatsApp real.")
        phone=c.execute("SELECT phone FROM users WHERE id=?",(row["seller"],)).fetchone()[0]
        return {"url":"https://wa.me/"+phone}

def restock(c,item,title):
    # INSERT SELECT crea un aviso por favorito dentro de la transacción de reposición.
    c.execute("""INSERT INTO notices(user,listing,title)
        SELECT user,listing,? FROM favorites WHERE listing=?""",(title,item))

@app.post("/api/listings",status_code=201)
def create(data:Offer,request:Request):
    # El vendedor siempre se obtiene de la sesión, nunca de un identificador enviado en el JSON.
    with db() as c:
        seller=session(c,request,("vendedor",))
        verified(seller)
        fingerprint=digest(data.model_dump_json(exclude={"request_id"}))
        if data.request_id:
            c.execute("DELETE FROM creation_requests WHERE expires<=unixepoch()")
            claimed=c.execute("INSERT OR IGNORE INTO creation_requests(user,key,fingerprint,expires) VALUES(?,?,?,?)",
                              (seller["id"],data.request_id,fingerprint,int(time.time())+604800)).rowcount
            if not claimed:
                previous=c.execute("SELECT fingerprint,listing FROM creation_requests WHERE user=? AND key=?",(seller["id"],data.request_id)).fetchone()
                if previous["fingerprint"]!=fingerprint or previous["listing"] is None:
                    raise HTTPException(409,"Esta solicitud ya fue procesada con otros datos. Recarga el formulario.")
                return {"id":previous["listing"]}
        values=(seller["id"],data.title,data.description,data.price,data.category,data.subject,data.mode,data.unit,data.stock,photo(data.photo))
        item=c.execute("""INSERT INTO listings(seller,title,description,price,category,subject,mode,unit,stock,photo)
            VALUES(?,?,?,?,?,?,?,?,?,?)""",values).lastrowid
        c.execute("UPDATE listings SET thumb=? WHERE id=?",(thumbnail(values[-1]),item))
        if data.request_id:
            c.execute("UPDATE creation_requests SET listing=? WHERE user=? AND key=?",(item,seller["id"],data.request_id))
        c.execute("DELETE FROM drafts WHERE user=? AND slot='new'",(seller["id"],))
        return {"id":item}

def owned(c,item,request):
    # Bloquea modificaciones concurrentes antes de leer el estado que se va a actualizar.
    user=session(c,request,("vendedor",))
    c.execute("BEGIN IMMEDIATE")
    return listing(c,item,user,owner=True)

@app.put("/api/listings/{item}")
def edit(item:int,data:Offer,request:Request):
    # Una foto vacía conserva los bytes existentes mediante COALESCE.
    with db() as c:
        old=owned(c,item,request)
        verified(session(c,request))
        image=photo(data.photo) if data.photo else None
        c.execute("""UPDATE listings SET title=?,description=?,price=?,category=?,subject=?,mode=?,unit=?,stock=?,
            photo=COALESCE(?,photo),thumb=COALESCE(?,thumb) WHERE id=?""",(data.title,data.description,data.price,data.category,data.subject,data.mode,data.unit,data.stock,image,thumbnail(image) if image else None,item))
        if data.stock and not old["stock"] and not old["paused"] and not old["hidden"]:
            # Solo el paso real de agotado a disponible dispara avisos.
            restock(c,item,data.title)
        c.execute("DELETE FROM drafts WHERE user=? AND slot=?",(old["seller"],str(item)))
    return {"id":item}

@app.patch("/api/listings/{item}")
def status(item:int,data:Status,request:Request):
    # El mapa cerrado de SQL impide convertir un nombre de campo en una inyección SQL.
    with db() as c:
        old=owned(c,item,request)
        sql={"stock":"UPDATE listings SET stock=? WHERE id=?","paused":"UPDATE listings SET paused=? WHERE id=?"}
        c.execute(sql[data.field],(data.value,item))
        if data.field=="stock" and data.value and not old["stock"] and not old["paused"] and not old["hidden"]:
            restock(c,item,old["title"])
    return {"ok":True}

@app.delete("/api/listings/{item}")
def delete(item:int,request:Request):
    # La papelera conserva dependencias durante siete días y no expone la publicación.
    with db() as c:
        owned(c,item,request)
        c.execute("UPDATE listings SET deleted_at=unixepoch() WHERE id=?",(item,))
        c.execute("DELETE FROM drafts WHERE user=? AND slot=?",(session(c,request)["id"],str(item)))
    return {"ok":True}

@app.put("/api/listings/{item}/favorite")
def favorite(item:int,data:Favorite,request:Request):
    # La clave compuesta usuario/publicación y OR IGNORE evitan favoritos duplicados.
    with db() as c:
        user=session(c,request)
        listing(c,item,user)
        key=(user["id"],item)
        c.execute("INSERT OR IGNORE INTO favorites VALUES(?,?)" if data.value else "DELETE FROM favorites WHERE user=? AND listing=?",key)
    return {"ok":True}

@app.post("/api/listings/{item}/report")
def report(item:int,data:Report,request:Request):
    # Cada usuario puede registrar un reporte por publicación.
    with db() as c:
        user=session(c,request)
        listing(c,item,user)
        changed=c.execute("INSERT OR IGNORE INTO reports(user,listing,reason) VALUES(?,?,?)",(user["id"],item,data.reason)).rowcount
        if not changed:
            raise HTTPException(409,"Ya reportaste esta publicación.")
    return {"ok":True}

@app.get("/api/shops/{seller}")
def shop(seller:int):
    # El perfil público indica si hay avatar sin incluir sus bytes en el JSON.
    with db() as c:
        row=c.execute("""SELECT u.name,v.name AS campus,u.demo,
                        CASE WHEN u.avatar IS NULL THEN 0 ELSE 1 END AS avatar
                        FROM users u JOIN universities v ON v.id=u.university
                        WHERE u.id=? AND u.role='vendedor'""",(seller,)).fetchone()
        if not row:
            raise HTTPException(404,"Emprendimiento no encontrado.")
        return {**dict(row),"reviews":[dict(r) for r in c.execute("""SELECT u.name,r.stars,r.body FROM reviews r JOIN users u ON u.id=r.user
                    WHERE r.seller=? ORDER BY r.rowid DESC""",(seller,))]}

@app.get("/api/shops/{seller}/avatar")
def shop_avatar(seller:int):
    # Solo los perfiles con rol vendedor exponen un avatar mediante esta ruta pública.
    with db() as c:
        row=c.execute("SELECT avatar FROM users WHERE id=? AND role='vendedor' AND avatar IS NOT NULL",(seller,)).fetchone()
        if not row:
            raise HTTPException(404,"Sin foto de perfil.")
        return Response(row["avatar"],media_type="image/webp",headers={"Cache-Control":"no-store"})

@app.put("/api/shops/{seller}/review")
def review(seller:int,data:Review,request:Request):
    # Una persona no puede reseñarse a sí misma; repetir la reseña actualiza la anterior.
    with db() as c:
        user=session(c,request)
        verified(user)
        if seller==user["id"] or not c.execute("SELECT id FROM users WHERE id=? AND role='vendedor'",(seller,)).fetchone():
            raise HTTPException(422,"Elige otro emprendimiento para reseñar.")
        c.execute("""INSERT INTO reviews(user,seller,stars,body) VALUES(?,?,?,?) ON CONFLICT(user,seller) DO UPDATE SET stars=excluded.stars,body=excluded.body""",
                  (user["id"],seller,data.stars,data.body))
    return {"ok":True}

@app.get("/api/notices")
def notices(request:Request):
    # Se omiten avisos de publicaciones que dejaron de ser públicas.
    with db() as c:
        user=session(c,request)
        return [dict(r) for r in c.execute("""SELECT n.* FROM notices n JOIN listings l ON l.id=n.listing
            WHERE n.user=? AND l.hidden=0 AND l.paused=0 AND l.deleted_at IS NULL ORDER BY n.id DESC LIMIT 100""",(user["id"],))]

@app.post("/api/notices/read")
def read(request:Request):
    # Marca únicamente los avisos pertenecientes a la sesión actual.
    with db() as c:
        c.execute("UPDATE notices SET seen=1 WHERE user=?",(session(c,request)["id"],))
    return {"ok":True}

@app.get("/api/admin")
def pending(request:Request):
    # El rol administrativo se comprueba antes de consultar los reportes pendientes.
    with db() as c:
        session(c,request,("admin",))
        return [dict(r) for r in c.execute("""SELECT r.*,l.title FROM reports r JOIN listings l ON l.id=r.listing
                                             WHERE state='pendiente' AND l.deleted_at IS NULL ORDER BY r.id""")]

@app.put("/api/admin/reports/{rid}")
def moderate(rid:int,data:Decision,request:Request):
    # La decisión y los estados relacionados se modifican juntos bajo bloqueo.
    with db() as c:
        session(c,request,("admin",))
        c.execute("BEGIN IMMEDIATE")
        row=c.execute("SELECT listing FROM reports WHERE id=? AND state='pendiente'",(rid,)).fetchone()
        if not row:
            raise HTTPException(409,"El reporte ya se resolvió o no existe.")
        if data.decision=="ocultar":
            # Al ocultar una oferta quedan resueltos todos sus reportes, no solo el seleccionado.
            c.execute("UPDATE listings SET hidden=1 WHERE id=?",(row[0],))
            c.execute("UPDATE reports SET state='oculto' WHERE listing=? AND state='pendiente'",(row[0],))
        else:
            c.execute("UPDATE reports SET state='descartado' WHERE id=?",(rid,))
    return {"ok":True}

@app.post("/api/admin/universities")
def university(data:University,request:Request):
    # Las universidades se administran desde una ruta protegida por rol.
    with db() as c:
        session(c,request,("admin",))
        try:
            c.execute("INSERT INTO universities(name,city) VALUES(?,?)",(data.name,data.city))
        except IntegrityError:
            raise HTTPException(409,"Esta universidad ya está registrada.")
    return {"ok":True}

@app.get("/")
def index():
    # El HTML se revalida y enlaza las versiones exactas de los archivos estáticos.
    html=(ROOT/"web/index.html").read_text(encoding="utf-8")
    for name,version in ASSET_VERSIONS.items():
        html=html.replace('/static/'+name,'/static/'+name+'?v='+version)
    return HTMLResponse(html)

# Solo web/ es pública: los archivos Python, .env y las bases locales no se sirven aquí.
app.mount("/static", StaticFiles(directory=ROOT/"web"),name="static")
