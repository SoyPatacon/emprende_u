"""Verificación de correo, sesiones y segundo factor con secretos cifrados."""
import base64
import hashlib
import hmac
import os
import secrets
import struct
import time
from urllib.parse import quote

from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import Field

from .core import db, digest, matches, session
from .mail import mail_ready, send_verification
from .models import Input

router = APIRouter(prefix="/api")


def limited(request, scope, identity, cap=12, window=600):
    """Reserva intentos atómicamente antes del trabajo costoso, entre procesos."""
    peer = request.client.host if request.client else "local"
    wait = 0
    keys = [(digest(scope+":ip:"+peer),60), (digest(scope+":account:"+identity.casefold()),cap)]
    with db() as c:
        c.execute("DELETE FROM attempts WHERE until<=unixepoch()")
        for key, maximum in keys:
            row = c.execute("""INSERT INTO attempts VALUES(?,1,unixepoch()+?)
                ON CONFLICT(key) DO UPDATE SET count=count+1 RETURNING count,until""",(key,window)).fetchone()
            if row["count"] > maximum:
                wait = max(wait, row["until"]-int(time.time()))
    if wait:
        raise HTTPException(429, f"Demasiados intentos. Vuelve a intentarlo en {max(1,wait)} segundos.", headers={"Retry-After":str(max(1,wait))})
    return keys[1][0]


def login_succeeded(key):
    with db() as c:
        c.execute("DELETE FROM attempts WHERE key=?",(key,))


def start_session(c, uid, response, request, mfa=False):
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    c.execute("DELETE FROM sessions WHERE expires<=unixepoch()")
    c.execute("INSERT INTO sessions(token,user,expires,id,agent,created,mfa) VALUES(?,?,?,?,?,?,?)",
              (digest(token),uid,now+604800,secrets.token_urlsafe(18),request.headers.get("user-agent", "Dispositivo desconocido")[:240],now,mfa))
    response.set_cookie("eu_session",token,max_age=604800,httponly=True,secure=os.getenv("EU_DEV_HTTP")!="1",samesite="strict",path="/")


def issue_verification(c, user):
    if not mail_ready():
        raise HTTPException(503,"La verificación por correo aún no está configurada. Contacta al responsable de la app.")
    token = secrets.token_urlsafe(32)
    c.execute("DELETE FROM auth_tokens WHERE expires<=unixepoch() OR (user=? AND kind='verify')",(user["id"],))
    c.execute("INSERT INTO auth_tokens(token,user,kind,expires) VALUES(?,?,'verify',?)",(digest(token),user["id"],int(time.time())+86400))
    send_verification(user["email"],token)


def verified(user):
    if not user["email_verified"]:
        raise HTTPException(403,"Confirma tu correo desde Cuenta → Seguridad antes de publicar o escribir reseñas.")


class Token(Input):
    token: str = Field(min_length=20,max_length=200)


class Password(Input):
    password: str = Field(min_length=1,max_length=128)


class Code(Input):
    code: str = Field(min_length=6,max_length=40)


class MFAChallenge(Code):
    token: str = Field(min_length=20,max_length=200)


@router.post("/email/verify")
def verify_email(data:Token, request:Request):
    limited(request,"verify",digest(data.token))
    with db() as c:
        row = c.execute("DELETE FROM auth_tokens WHERE token=? AND kind='verify' AND expires>unixepoch() RETURNING user",(digest(data.token),)).fetchone()
        if not row:
            raise HTTPException(400,"El enlace venció o ya fue utilizado. Solicita uno nuevo desde Seguridad.")
        c.execute("UPDATE users SET email_verified=1 WHERE id=?",(row[0],))
    return {"ok":True}


@router.post("/email/resend")
def resend_email(request:Request):
    with db() as c:
        user = session(c,request)
    limited(request,"verify-send",str(user["id"]),cap=3)
    with db() as c:
        if not user["email_verified"]:
            issue_verification(c,user)
    return {"message":"Revisa tu correo y la carpeta Spam. El enlace vence en 24 horas."}


@router.get("/sessions")
def sessions(request:Request):
    with db() as c:
        user = session(c,request)
        return [dict(r) for r in c.execute("""SELECT id,agent,created,expires,CASE WHEN token=? THEN 1 ELSE 0 END AS current
            FROM sessions WHERE user=? AND expires>unixepoch() ORDER BY created DESC""",(digest(request.cookies.get("eu_session","")),user["id"]))]


@router.delete("/sessions/{sid}")
def revoke_session(sid:str, request:Request, response:Response):
    with db() as c:
        user = session(c,request)
        row = c.execute("DELETE FROM sessions WHERE id=? AND user=? RETURNING token",(sid,user["id"])).fetchone()
        if not row:
            raise HTTPException(404,"Sesión no disponible.")
        if row[0] == digest(request.cookies.get("eu_session","")):
            response.delete_cookie("eu_session")
    return {"ok":True}


@router.post("/sessions/revoke-all")
def revoke_all(request:Request,response:Response):
    with db() as c:
        user = session(c,request)
        c.execute("DELETE FROM sessions WHERE user=?",(user["id"],))
        c.execute("DELETE FROM auth_tokens WHERE user=? AND kind IN ('mfa-login','mfa-setup')",(user["id"],))
    response.delete_cookie("eu_session")
    return {"ok":True}


def cipher():
    try:
        return Fernet(os.environ.get("EU_MFA_KEY","").encode())
    except (ValueError, TypeError):
        raise HTTPException(503,"El responsable debe configurar EU_MFA_KEY para habilitar el segundo factor.") from None


def totp(secret, step):
    raw = base64.b32decode(secret)
    value = hmac.new(raw,struct.pack(">Q",step),hashlib.sha1).digest()
    offset = value[-1] & 15
    return str((struct.unpack(">I",value[offset:offset+4])[0] & 0x7fffffff) % 1000000).zfill(6)


def decrypt(value):
    try:
        return cipher().decrypt(value.encode()).decode()
    except InvalidToken:
        raise HTTPException(503,"No se pudo abrir el segundo factor. Contacta al responsable del servidor.") from None


def consume_code(c, user, code):
    """CAS impide reutilizar un TOTP; los códigos de recuperación se consumen."""
    code = code.strip().replace(" ","").upper()
    if len(code)==6 and code.isascii() and code.isdigit():
        secret = decrypt(user["mfa_secret"])
        now = int(time.time())//30
        for step in (now,now-1,now+1):
            if hmac.compare_digest(totp(secret,step),code):
                return bool(c.execute("UPDATE users SET mfa_last=? WHERE id=? AND mfa_last<?",(step,user["id"],step)).rowcount)
        return False
    return bool(c.execute("DELETE FROM auth_recovery WHERE user=? AND code=?",(user["id"],digest(code))).rowcount)


def mfa_challenge(c,user):
    token = secrets.token_urlsafe(32)
    c.execute("DELETE FROM auth_tokens WHERE expires<=unixepoch()")
    c.execute("INSERT INTO auth_tokens(token,user,kind,expires) VALUES(?,?,'mfa-login',?)",(digest(token),user["id"],int(time.time())+300))
    return {"mfa_required":True,"token":token}


@router.post("/mfa/login")
def mfa_login(data:MFAChallenge,request:Request,response:Response):
    limited(request,"mfa-login-token",digest(data.token),cap=5)
    with db() as c:
        row = c.execute("SELECT user FROM auth_tokens WHERE token=? AND kind='mfa-login' AND expires>unixepoch()",(digest(data.token),)).fetchone()
    if not row:
        raise HTTPException(400,"El acceso venció. Inicia sesión de nuevo.")
    limited(request,"mfa-login-user",str(row[0]),cap=5)
    with db() as c:
        token = c.execute("DELETE FROM auth_tokens WHERE token=? AND kind='mfa-login' AND expires>unixepoch() RETURNING user",(digest(data.token),)).fetchone()
        if not token:
            raise HTTPException(400,"El acceso venció. Inicia sesión de nuevo.")
        user = c.execute("SELECT id,mfa_secret FROM users WHERE id=?",(token[0],)).fetchone()
        if not user["mfa_secret"] or not consume_code(c,user,data.code):
            # Revertir conserva el desafío para corregir el código; el límite ya se confirmó.
            raise HTTPException(401,"Código incorrecto o ya utilizado.")
        start_session(c,user["id"],response,request,mfa=True)
        c.execute("DELETE FROM attempts WHERE key=?",(digest("mfa-login-user:account:"+str(user["id"])),))
    return {"ok":True}


@router.post("/mfa/setup")
def setup_mfa(data:Password,request:Request):
    with db() as c:
        user = session(c,request)
    limited(request,"mfa-setup",str(user["id"]),cap=5)
    with db() as c:
        stored = c.execute("SELECT password,mfa_secret FROM users WHERE id=?",(user["id"],)).fetchone()
        if user["role"]!="admin":
            raise HTTPException(403,"El segundo factor está disponible para administradores.")
        if stored["mfa_secret"]:
            raise HTTPException(409,"El segundo factor ya está activo.")
        if not matches(data.password,stored["password"]):
            raise HTTPException(401,"Contraseña incorrecta.")
        secret = base64.b32encode(secrets.token_bytes(20)).decode()
        encrypted = cipher().encrypt(secret.encode()).decode()
        c.execute("DELETE FROM auth_tokens WHERE user=? AND kind='mfa-setup'",(user["id"],))
        c.execute("INSERT INTO auth_tokens VALUES(?,?,'mfa-setup',?,?)",(digest("setup:"+str(user["id"])),user["id"],int(time.time())+600,encrypted))
    return {"secret":secret,"uri":"otpauth://totp/"+quote("Emprende U:"+user["email"],safe="")+"?secret="+secret+"&issuer=Emprende%20U&digits=6&period=30"}


@router.post("/mfa/enable")
def enable_mfa(data:Code,request:Request,response:Response):
    with db() as c:
        user = session(c,request)
    limited(request,"mfa-enable",str(user["id"]),cap=5)
    with db() as c:
        row = c.execute("DELETE FROM auth_tokens WHERE user=? AND kind='mfa-setup' AND expires>unixepoch() RETURNING payload",(user["id"],)).fetchone()
        if user["role"]!="admin" or not row:
            raise HTTPException(400,"Configura el segundo factor nuevamente.")
        secret = decrypt(row[0])
        step = int(time.time())//30
        if not hmac.compare_digest(totp(secret,step),data.code.strip()):
            raise HTTPException(401,"Código incorrecto. Revisa la hora de tu dispositivo.")
        changed = c.execute("UPDATE users SET mfa_secret=?,mfa_last=? WHERE id=? AND mfa_secret=''",(row[0],step,user["id"])).rowcount
        if not changed:
            raise HTTPException(409,"El segundo factor ya está activo.")
        recovery = [secrets.token_hex(8).upper() for _ in range(8)]
        for code in recovery:
            c.execute("INSERT INTO auth_recovery VALUES(?,?)",(user["id"],digest(code)))
        c.execute("DELETE FROM sessions WHERE user=?",(user["id"],))
        c.execute("DELETE FROM auth_tokens WHERE user=? AND kind='mfa-login'",(user["id"],))
        start_session(c,user["id"],response,request,mfa=True)
    return {"recovery_codes":recovery}
