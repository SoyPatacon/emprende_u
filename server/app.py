import os
import secrets
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import Headers

from .core import CATEGORIES, COLUMNS, JOIN, ROOT, VERSION, IntegrityError, db, digest, initialize, listing, matches, password_hash, photo, session
from .models import Avatar, Decision, Favorite, Login, Offer, Report, Review, Signup, Status, University, ForgotPassword, ResetPassword
from .mail import send_reset, mail_ready
from dotenv import load_dotenv

load_dotenv(ROOT / '.env')

@asynccontextmanager
async def lifespan(app):
    initialize()
    yield

app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in ("POST","PATCH","PUT","DELETE"):
            return await self.app(scope,receive,send)
        headers = Headers(scope=scope)
        if headers.get("x-emprende-action") != "1":
            return await JSONResponse({"detail":"Origen de solicitud no permitido."},403)(scope,receive,send)
        chunks, total = [], 0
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
            if chunks:
                value = b"".join(chunks)
                chunks.clear()
                return {"type":"http.request","body":value,"more_body":False}
            return await receive()
        await self.app(scope,replay,send)

app.add_middleware(BodyLimit)

@app.middleware("http")
async def secure_headers(request, call_next):
    result = await call_next(request)
    result.headers.update({
        "X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","X-Frame-Options":"DENY",
        "Content-Security-Policy":"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
        "Cache-Control":"no-store" if request.url.path.startswith("/api") else "no-cache"
    })
    return result

@app.exception_handler(RequestValidationError)
async def invalid(request,exc):
    # Never echo rejected input, including passwords and uploaded bytes.
    message = next((e["msg"].removeprefix("Value error, ") for e in exc.errors() if e["type"]=="value_error"),"Revisa los campos del formulario.")
    return JSONResponse({"detail":message},422)

def throttle(request, email):
    peer = request.client.host if request.client else "local"
    blocked = False
    with db() as c:
        c.execute("DELETE FROM attempts WHERE until<=unixepoch()")
        for key, cap in [(digest("ip:"+peer),60),(digest("mail:"+email.casefold()),12)]:
            c.execute("""INSERT INTO attempts VALUES(?,1,unixepoch()+600)
                ON CONFLICT(key) DO UPDATE SET count=count+1""",(key,))
            if c.execute("SELECT count FROM attempts WHERE key=?",(key,)).fetchone()[0]>cap:
                blocked = True
    if blocked:
        raise HTTPException(429,"Demasiados intentos. Inténtalo en diez minutos.")

def start_session(c, uid, response):
    token=secrets.token_urlsafe(32)
    c.execute("DELETE FROM sessions WHERE expires<=unixepoch()")
    c.execute("INSERT INTO sessions VALUES(?,?,?)",(digest(token),uid,int(time.time())+604800))
    response.set_cookie("eu_session",token,max_age=604800,httponly=True,secure=os.getenv("EU_DEV_HTTP")!="1",samesite="strict",path="/")

@app.get("/api/bootstrap")
def bootstrap(request:Request):
    with db() as c:
        return {"user":session(c,request,required=False),"categories":CATEGORIES,
                "universities":[dict(r) for r in c.execute("SELECT * FROM universities ORDER BY name")],
                "operator":os.getenv("EU_OPERATOR",""),"privacy_email":os.getenv("EU_PRIVACY_EMAIL","")}

@app.post("/api/signup",status_code=201)
def signup(data:Signup,request:Request,response:Response):
    throttle(request,data.email)
    with db() as c:
        if not c.execute("SELECT id FROM universities WHERE id=?",(data.university,)).fetchone():
            raise HTTPException(422,"Selecciona una universidad válida.")
        try:
            uid=c.execute("""INSERT INTO users(name,email,password,role,university,phone,accepted)
                VALUES(?,?,?,?,?,?,?)""",(data.name,data.email.casefold(),password_hash(data.password),data.role,data.university,data.phone,VERSION)).lastrowid
        except IntegrityError:
            raise HTTPException(409,"No se pudo registrar esta cuenta.")
        start_session(c,uid,response)
    return {"ok":True}

@app.post("/api/login")
def login(data:Login,request:Request,response:Response):
    throttle(request,data.email)
    with db() as c:
        user=c.execute("SELECT id,password FROM users WHERE email=? AND demo=0",(data.email.casefold(),)).fetchone()
        stored=user["password"] if user else "0"*32+"."+"0"*128
        if not matches(data.password,stored) or not user:
            raise HTTPException(401,"Correo o contraseña incorrectos.")
        start_session(c,user["id"],response)
    return {"ok":True}

@app.post("/api/logout")
def logout(request:Request,response:Response):
    with db() as c:
        c.execute("DELETE FROM sessions WHERE token=?",(digest(request.cookies.get("eu_session","")),))
    response.delete_cookie("eu_session")
    return {"ok":True}

@app.get("/api/profile/avatar")
def profile_avatar(request:Request):
    with db() as c:
        user=session(c,request)
        row=c.execute("SELECT avatar FROM users WHERE id=?",(user["id"],)).fetchone()
        if not row or row["avatar"] is None:
            raise HTTPException(404,"Sin foto de perfil.")
        return Response(row["avatar"],media_type="image/webp",headers={"Cache-Control":"no-store"})

@app.put("/api/profile/avatar")
def update_avatar(data:Avatar,request:Request):
    with db() as c:
        user=session(c,request)
        c.execute("UPDATE users SET avatar=? WHERE id=?",(photo(data.photo,512,True),user["id"]))
    return {"ok":True}

@app.delete("/api/profile/avatar")
def remove_avatar(request:Request):
    with db() as c:
        user=session(c,request)
        c.execute("UPDATE users SET avatar=NULL WHERE id=?",(user["id"],))
    return {"ok":True}

@app.post("/api/password/forgot")
def forgot_password(data:ForgotPassword, request:Request):
    throttle(request, data.email)
    if not mail_ready():
        raise HTTPException(503, "La recuperación por correo aún no está configurada. Contacta al responsable de la app.")
    with db() as c:
        user = c.execute("SELECT id FROM users WHERE email=? AND demo=0", (data.email.casefold(),)).fetchone()
        if user:
            token = secrets.token_urlsafe(32)
            c.execute("DELETE FROM password_resets WHERE expires<=unixepoch()")
            c.execute("INSERT INTO password_resets VALUES(?,?,?)", (digest(token), user["id"], int(time.time())+1800))
            send_reset(data.email, token)
    return {"message":"Si el correo está registrado, recibirás un enlace válido por 30 minutos. Revisa también Spam."}

@app.post("/api/password/reset")
def reset_password(data:ResetPassword, request:Request, response:Response):
    throttle(request, "reset:" + digest(data.token))
    hashed = password_hash(data.password)
    with db() as c:
        row = c.execute("DELETE FROM password_resets WHERE token=? AND expires>unixepoch() RETURNING user", (digest(data.token),)).fetchone()
        if not row:
            raise HTTPException(400, "El enlace venció o ya fue utilizado. Solicita uno nuevo.")
        c.execute("UPDATE users SET password=? WHERE id=?", (hashed,row["user"]))
        c.execute("DELETE FROM sessions WHERE user=?", (row["user"],))
        c.execute("DELETE FROM password_resets WHERE user=?", (row["user"],))
    response.delete_cookie("eu_session")
    return {"ok":True}

@app.get("/api/listings")
def catalog(request:Request,q:str="",category:str="",university:int=0,stock:bool=False,scope:str="all",seller:int=0,academic:bool=False,offset:int=0):
    where=["l.hidden=0","l.paused=0"]
    params=[]
    with db() as c:
        if scope=="mine":
            user=session(c,request,("vendedor",))
            where=["l.seller=?"]
            params.append(user["id"])
        elif scope=="favorites":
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
            where.append("(instr(lower(l.title || ' ' || l.description || ' ' || l.subject || ' ' || u.name),lower(?))>0)")
            params.append(q.strip()[:120])
        if stock:
            where.append("l.stock=1")
        rows=c.execute("SELECT "+COLUMNS+JOIN+" WHERE "+" AND ".join(where)+" ORDER BY l.id DESC LIMIT 25 OFFSET ?",(*params,max(offset,0))).fetchall()
        return {"items":[dict(row) for row in rows[:24]],"more":len(rows)>24}

@app.get("/api/listings/{item}")
def detail(item:int,request:Request):
    with db() as c:
        user=session(c,request,required=False)
        row=listing(c,item,user)
        uid=user["id"] if user else 0
        row["favorite"]=bool(c.execute("SELECT 1 FROM favorites WHERE listing=? AND user=?",(item,uid)).fetchone())
        return row

@app.get("/api/listings/{item}/photo")
def image(item:int,request:Request):
    with db() as c:
        listing(c,item,session(c,request,required=False))
        return Response(c.execute("SELECT photo FROM listings WHERE id=?",(item,)).fetchone()[0],media_type="image/webp")

@app.get("/api/listings/{item}/contact")
def contact(item:int,request:Request):
    with db() as c:
        user=session(c,request)
        row=listing(c,item,user)
        if row["demo"]:
            raise HTTPException(409,"Esta muestra no tiene un número de WhatsApp real.")
        phone=c.execute("SELECT phone FROM users WHERE id=?",(row["seller"],)).fetchone()[0]
        return {"url":"https://wa.me/"+phone}

def restock(c,item,title):
    c.execute("""INSERT INTO notices(user,listing,title)
        SELECT user,listing,? FROM favorites WHERE listing=?""",(title,item))

@app.post("/api/listings",status_code=201)
def create(data:Offer,request:Request):
    with db() as c:
        seller=session(c,request,("vendedor",))
        values=(seller["id"],data.title,data.description,data.price,data.category,data.subject,data.mode,data.unit,data.stock,photo(data.photo))
        item=c.execute("""INSERT INTO listings(seller,title,description,price,category,subject,mode,unit,stock,photo)
            VALUES(?,?,?,?,?,?,?,?,?,?)""",values).lastrowid
        return {"id":item}

def owned(c,item,request):
    user=session(c,request,("vendedor",))
    c.execute("BEGIN IMMEDIATE")
    return listing(c,item,user,owner=True)

@app.put("/api/listings/{item}")
def edit(item:int,data:Offer,request:Request):
    with db() as c:
        old=owned(c,item,request)
        c.execute("""UPDATE listings SET title=?,description=?,price=?,category=?,subject=?,mode=?,unit=?,stock=?,
            photo=COALESCE(?,photo) WHERE id=?""",(data.title,data.description,data.price,data.category,data.subject,data.mode,data.unit,data.stock,photo(data.photo) if data.photo else None,item))
        if data.stock and not old["stock"] and not old["paused"] and not old["hidden"]:
            restock(c,item,data.title)
    return {"id":item}

@app.patch("/api/listings/{item}")
def status(item:int,data:Status,request:Request):
    with db() as c:
        old=owned(c,item,request)
        sql={"stock":"UPDATE listings SET stock=? WHERE id=?","paused":"UPDATE listings SET paused=? WHERE id=?"}
        c.execute(sql[data.field],(data.value,item))
        if data.field=="stock" and data.value and not old["stock"] and not old["paused"] and not old["hidden"]:
            restock(c,item,old["title"])
    return {"ok":True}

@app.delete("/api/listings/{item}")
def delete(item:int,request:Request):
    with db() as c:
        owned(c,item,request)
        c.execute("DELETE FROM listings WHERE id=?",(item,))
    return {"ok":True}

@app.put("/api/listings/{item}/favorite")
def favorite(item:int,data:Favorite,request:Request):
    with db() as c:
        user=session(c,request)
        listing(c,item,user)
        key=(user["id"],item)
        c.execute("INSERT OR IGNORE INTO favorites VALUES(?,?)" if data.value else "DELETE FROM favorites WHERE user=? AND listing=?",key)
    return {"ok":True}

@app.post("/api/listings/{item}/report")
def report(item:int,data:Report,request:Request):
    with db() as c:
        user=session(c,request)
        listing(c,item,user)
        changed=c.execute("INSERT OR IGNORE INTO reports(user,listing,reason) VALUES(?,?,?)",(user["id"],item,data.reason)).rowcount
        if not changed:
            raise HTTPException(409,"Ya reportaste esta publicación.")
    return {"ok":True}

@app.get("/api/shops/{seller}")
def shop(seller:int):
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
    with db() as c:
        row=c.execute("SELECT avatar FROM users WHERE id=? AND role='vendedor' AND avatar IS NOT NULL",(seller,)).fetchone()
        if not row:
            raise HTTPException(404,"Sin foto de perfil.")
        return Response(row["avatar"],media_type="image/webp",headers={"Cache-Control":"no-store"})

@app.put("/api/shops/{seller}/review")
def review(seller:int,data:Review,request:Request):
    with db() as c:
        user=session(c,request)
        if seller==user["id"] or not c.execute("SELECT id FROM users WHERE id=? AND role='vendedor'",(seller,)).fetchone():
            raise HTTPException(422,"Elige otro emprendimiento para reseñar.")
        c.execute("""INSERT INTO reviews(user,seller,stars,body) VALUES(?,?,?,?) ON CONFLICT(user,seller) DO UPDATE SET stars=excluded.stars,body=excluded.body""",
                  (user["id"],seller,data.stars,data.body))
    return {"ok":True}

@app.get("/api/notices")
def notices(request:Request):
    with db() as c:
        user=session(c,request)
        return [dict(r) for r in c.execute("""SELECT n.* FROM notices n JOIN listings l ON l.id=n.listing
            WHERE n.user=? AND l.hidden=0 AND l.paused=0 ORDER BY n.id DESC LIMIT 100""",(user["id"],))]

@app.post("/api/notices/read")
def read(request:Request):
    with db() as c:
        c.execute("UPDATE notices SET seen=1 WHERE user=?",(session(c,request)["id"],))
    return {"ok":True}

@app.get("/api/admin")
def pending(request:Request):
    with db() as c:
        session(c,request,("admin",))
        return [dict(r) for r in c.execute("""SELECT r.*,l.title FROM reports r JOIN listings l ON l.id=r.listing
                                             WHERE state='pendiente' ORDER BY r.id""")]

@app.put("/api/admin/reports/{rid}")
def moderate(rid:int,data:Decision,request:Request):
    with db() as c:
        session(c,request,("admin",))
        c.execute("BEGIN IMMEDIATE")
        row=c.execute("SELECT listing FROM reports WHERE id=? AND state='pendiente'",(rid,)).fetchone()
        if not row:
            raise HTTPException(409,"El reporte ya se resolvió o no existe.")
        if data.decision=="ocultar":
            c.execute("UPDATE listings SET hidden=1 WHERE id=?",(row[0],))
            c.execute("UPDATE reports SET state='oculto' WHERE listing=? AND state='pendiente'",(row[0],))
        else:
            c.execute("UPDATE reports SET state='descartado' WHERE id=?",(rid,))
    return {"ok":True}

@app.post("/api/admin/universities")
def university(data:University,request:Request):
    with db() as c:
        session(c,request,("admin",))
        try:
            c.execute("INSERT INTO universities(name,city) VALUES(?,?)",(data.name,data.city))
        except IntegrityError:
            raise HTTPException(409,"Esta universidad ya está registrada.")
    return {"ok":True}

@app.get("/")
def index():
    return FileResponse(ROOT/"web/index.html")

app.mount("/static", StaticFiles(directory=ROOT/"web"),name="static")
