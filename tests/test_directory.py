"""Integration tests use a temporary SQLite file and independent HTTPS sessions."""
import base64
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from server.app import app
from server.core import CATEGORIES, ROOT, db, initialize

class DirectoryTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env=patch.dict(os.environ,{"EU_DATABASE":str(Path(tmp.name)/"test.sqlite3"),"EU_DEV_HTTP":"0"})
        env.start()
        self.addCleanup(env.stop)
        initialize()
        self.guest=self.client()
        self.offer={"title":"Cálculo diferencial","description":"Clase individual de derivadas","price":20000,
                    "category":CATEGORIES[-2],"subject":"Cálculo I","mode":"Virtual","unit":"hora","stock":True,
                    "photo":base64.b64encode((ROOT/"web/assets/sample5.webp").read_bytes()).decode()}
        self.seller=self.account("vendedor","taller")
        self.buyer=self.account("comprador","ana")
        self.item=self.seller.post("/api/listings",json=self.offer).json()["id"]
        self.url=f"/api/listings/{self.item}"

    def client(self):
        c=TestClient(app,base_url="https://testserver",headers={"X-Emprende-Action":"1"})
        self.addCleanup(c.close)
        return c

    def account(self,role,name):
        c=self.client()
        response=c.post("/api/signup",json={"role":role,"university":1,"name":name,"email":f"{name}@example.org",
                    "password":"contraseña temporal de prueba","phone":"573001234567" if role=="vendedor" else "","accepted":True})
        self.assertEqual(response.status_code,201,response.text)
        for flag in ["HttpOnly","Secure","SameSite=strict"]:
            self.assertIn(flag,response.headers["set-cookie"])
        return c

    def test_access_and_session(self):
        self.assertEqual(self.guest.get(self.url+"/contact").status_code,401)
        for url in [self.url,"/api/listings","/api/shops/1","/api/bootstrap"]:
            self.assertNotIn("573001234567",self.guest.get(url).text)
        self.assertEqual(self.buyer.get(self.url+"/contact").json()["url"],"https://wa.me/573001234567")
        self.assertEqual(self.buyer.post("/api/listings",json=self.offer).status_code,403)
        other=self.account("vendedor","otro")
        for action in [lambda:other.delete(self.url),lambda:other.put(self.url,json=self.offer),
                       lambda:other.patch(self.url,json={"field":"stock","value":False})]:
            self.assertEqual(action().status_code,403)
        self.assertEqual(self.buyer.get("/api/admin").status_code,403)
        self.assertEqual(self.buyer.post("/api/logout").status_code,200)
        self.assertEqual(self.buyer.get(self.url+"/contact").status_code,401)
        self.assertEqual(self.buyer.post("/api/login",json={"email":"ana@example.org","password":"contraseña temporal de prueba"}).status_code,200)
        with db() as c:
            self.assertNotIn("temporal",c.execute("SELECT password FROM users LIMIT 1").fetchone()[0])
        self.assertTrue(self.buyer.get('/api/bootstrap').json()['user'])

    def test_filters_edit_pause_delete(self):
        def count(**params):
            return len(self.guest.get("/api/listings",params=params).json()["items"])
        self.assertEqual(count(q="derivadas",university=1,academic=True,category="Tutorías"),1)
        for filt in [{"q":"O'Brien"},{"university":999},{"category":"Comida"}]:
            self.assertEqual(count(**filt),0)
        self.assertEqual(self.seller.put(self.url,json={**self.offer,"photo":"","price":30000}).status_code,200)
        self.assertEqual(self.guest.get(self.url).json()["price"],30000)
        self.assertEqual(self.guest.get(self.url+"/photo").headers["content-type"],"image/webp")
        self.seller.patch(self.url,json={"field":"stock","value":False})
        self.assertEqual(count(stock=True),0)
        self.seller.patch(self.url,json={"field":"paused","value":True})
        self.assertEqual(count(),0)
        self.assertEqual(self.guest.get(self.url+"/photo").status_code,404)
        self.assertEqual(len(self.seller.get("/api/listings?scope=mine").json()["items"]),1)
        self.seller.patch(self.url,json={"field":"paused","value":False})
        self.assertEqual(self.seller.delete(self.url).status_code,200)
        self.assertEqual(self.guest.get(self.url).status_code,404)

    def test_favorites_restock_reviews(self):
        seller=self.guest.get(self.url).json()["seller"]
        self.buyer.put(self.url+"/favorite",json={"value":True})
        self.assertEqual(len(self.buyer.get("/api/listings?scope=favorites").json()["items"]),1)
        for stock in [False,True,True]:
            self.seller.patch(self.url,json={"field":"stock","value":stock})
        notifications=self.buyer.get("/api/notices").json()
        self.assertEqual(len(notifications),1)
        self.assertEqual(notifications[0]["listing"],self.item)
        self.assertEqual(self.seller.get("/api/notices").json(),[])
        self.buyer.post("/api/notices/read")
        self.assertEqual(self.buyer.get("/api/notices").json()[0]["seen"],1)
        for stars in [4,5]:
            self.assertEqual(self.buyer.put(f"/api/shops/{seller}/review",json={"stars":stars,"body":"Buena clase"}).status_code,200)
        self.assertEqual(self.guest.get(f"/api/shops/{seller}").json()["reviews"],[{"name":"ana","stars":5,"body":"Buena clase"}])
        self.buyer.put(self.url+"/favorite",json={"value":False})
        self.assertEqual(self.buyer.get("/api/listings?scope=favorites").json()["items"],[])

    def test_moderation_and_multiple_campuses(self):
        admin=self.account("comprador","equipo")
        with db() as c:
            c.execute("UPDATE users SET role='admin' WHERE email=?",("equipo@example.org",))
        added=admin.post("/api/admin/universities",json={"name":"Campus Oriente","city":"Acacías"})
        self.assertEqual(added.status_code,200)
        self.assertEqual(len(self.guest.get("/api/bootstrap").json()["universities"]),2)
        self.buyer.post(self.url+"/report",json={"reason":"Descripción inexacta"})
        rid=admin.get("/api/admin").json()[0]["id"]
        self.assertEqual(admin.put(f"/api/admin/reports/{rid}",json={"decision":"ocultar"}).status_code,200)
        self.assertEqual(self.guest.get(self.url).status_code,404)
        self.seller.patch(self.url,json={"field":"paused","value":False})
        self.assertEqual(self.guest.get(self.url).status_code,404)
        self.assertEqual(self.seller.get(self.url).json()["hidden"],1)

    def test_rejects_invalid_data_and_cross_origin_forms(self):
        self.assertEqual(self.seller.post("/api/listings",json={**self.offer,"subject":""}).status_code,422)
        self.assertEqual(self.seller.post("/api/listings",json={**self.offer,"photo":"bad bytes"}).status_code,422)
        restricted=self.client()
        del restricted.headers["X-Emprende-Action"]
        self.assertEqual(restricted.post("/api/logout").status_code,403)
        payload={"role":"admin","university":1,"name":"administrador","email":"other@example.org","password":"privada de prueba","phone":"","accepted":True}
        denied=self.guest.post("/api/signup",json=payload)
        self.assertEqual(denied.status_code,422)
        self.assertNotIn(payload["password"],denied.text)

if __name__=="__main__":
    unittest.main()
