"""Papelera recuperable y borradores privados del vendedor."""
import json
import time

from fastapi import APIRouter, HTTPException, Request
from pydantic import Field

from .core import db, listing, photo, session
from .models import Input

router = APIRouter(prefix="/api")


def purge_trash(c):
    # Se ejecuta al consultar catálogo/papelera; nunca recupera elementos vencidos.
    c.execute("DELETE FROM listings WHERE deleted_at IS NOT NULL AND deleted_at<=unixepoch()-604800")


@router.get("/trash")
def trash(request:Request):
    with db() as c:
        user = session(c,request,("vendedor",))
        purge_trash(c)
        return [dict(r) for r in c.execute("SELECT id,title,deleted_at,deleted_at+604800 AS expires FROM listings WHERE seller=? AND deleted_at IS NOT NULL ORDER BY deleted_at DESC",(user["id"],))]


@router.post("/trash/{item}/restore")
def restore(item:int,request:Request):
    with db() as c:
        user = session(c,request,("vendedor",))
        # La condición temporal y la propiedad se verifican en la misma escritura.
        changed = c.execute("UPDATE listings SET deleted_at=NULL WHERE id=? AND seller=? AND deleted_at>unixepoch()-604800",(item,user["id"])).rowcount
        if not changed:
            raise HTTPException(404,"La publicación no está disponible para restaurar.")
    return {"id":item}


class Draft(Input):
    title: str = Field(default="",max_length=100)
    description: str = Field(default="",max_length=1200)
    category: str = Field(default="",max_length=40)
    price: str = Field(default="",max_length=30)
    subject: str = Field(default="",max_length=100)
    mode: str = Field(default="",max_length=20)
    unit: str = Field(default="",max_length=20)
    stock: bool = True
    photo: str = Field(default="",max_length=2800000)


def draft_owner(c,request,slot):
    user = session(c,request,("vendedor",))
    if slot!="new":
        if not slot.isascii() or not slot.isdigit() or str(int(slot))!=slot:
            raise HTTPException(404,"Borrador no disponible.")
        listing(c,int(slot),user,owner=True)
    return user


@router.get("/drafts")
def drafts(request:Request):
    with db() as c:
        user = session(c,request,("vendedor",))
        return [{"slot":r["slot"],"updated":r["updated"],"title":json.loads(r["payload"])["title"]} for r in c.execute("SELECT slot,payload,updated FROM drafts WHERE user=? ORDER BY updated DESC",(user["id"],))]


@router.get("/drafts/{slot}")
def get_draft(slot:str,request:Request):
    with db() as c:
        user = draft_owner(c,request,slot)
        row = c.execute("SELECT payload FROM drafts WHERE user=? AND slot=?",(user["id"],slot)).fetchone()
        return json.loads(row[0]) if row else None


@router.put("/drafts/{slot}")
def save_draft(slot:str,data:Draft,request:Request):
    with db() as c:
        user = draft_owner(c,request,slot)
        if data.photo:
            photo(data.photo)  # Comprueba también los bytes, no solo su longitud.
        c.execute("""INSERT INTO drafts VALUES(?,?,?,?) ON CONFLICT(user,slot)
            DO UPDATE SET payload=excluded.payload,updated=excluded.updated""",(user["id"],slot,data.model_dump_json(),int(time.time())))
    return {"ok":True}


@router.delete("/drafts/{slot}")
def delete_draft(slot:str,request:Request):
    with db() as c:
        user = session(c,request,("vendedor",))
        c.execute("DELETE FROM drafts WHERE user=? AND slot=?",(user["id"],slot))
    return {"ok":True}
