"""Pruebas de rutas reales con datos aislados y sesiones HTTPS independientes."""
# unittest organiza los casos y patch sustituye entorno o servicios externos durante cada prueba.
import base64
import io
import os
import tempfile
import unittest
import uuid
from urllib.parse import quote
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image

from server.app import app
from server.core import CATEGORIES, ROOT, db, initialize
from cryptography.fernet import Fernet

class DirectoryCase(unittest.TestCase):
    def setUp(self):
        # Cada caso recibe un directorio propio que se elimina con addCleanup.
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        url = os.getenv('EU_TEST_POSTGRES', '')
        if url:
            # PostgreSQL usa un esquema único para no mezclar los datos de dos ejecuciones.
            import psycopg
            from psycopg import sql
            schema = 'test_' + uuid.uuid4().hex
            with psycopg.connect(url) as c:
                c.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
            def cleanup_schema():
                with psycopg.connect(url) as c:
                    c.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))
            self.addCleanup(cleanup_schema)
            test_url = url + ('&' if '?' in url else '?') + 'options=' + quote('-c search_path='+schema)
        else:
            test_url = ''
        # Reemplaza la configuración local antes de abrir conexiones o inicializar tablas.
        env=patch.dict(os.environ,{"EU_DATABASE":str(Path(tmp.name)/"test.sqlite3"),"EU_DEV_HTTP":"0", "DATABASE_URL":test_url, "RENDER":"", "EU_MFA_KEY":Fernet.generate_key().decode()})
        env.start()
        self.addCleanup(env.stop)
        mail=patch('server.security.send_verification')
        self.verification=mail.start()
        self.addCleanup(mail.stop)
        ready=patch('server.security.mail_ready',return_value=True)
        ready.start()
        self.addCleanup(ready.stop)
        initialize()
        self.guest=self.client() # Visitante sin cookie de sesión.
        image=io.BytesIO()
        Image.new('RGB',(640,640),'#6B6B6B').save(image,'WEBP')
        self.offer={"title":"Cálculo diferencial","description":"Clase individual de derivadas","price":20000,
                    "category":CATEGORIES[-2],"subject":"Cálculo I","mode":"Virtual","unit":"hora","stock":True,
                    "photo":base64.b64encode(image.getvalue()).decode()}
        self.seller=self.account("vendedor","taller")
        self.buyer=self.account("comprador","ana")
        self.item=self.seller.post("/api/listings",json=self.offer).json()["id"]
        self.url=f"/api/listings/{self.item}"

    def client(self):
        # TestClient ejecuta las rutas sin abrir un puerto y mantiene su propio almacén de cookies.
        c=TestClient(app,base_url="https://testserver",headers={"X-Emprende-Action":"1"})
        self.addCleanup(c.close)
        return c

    def account(self,role,name):
        # Registra mediante la API para que la prueba use el mismo flujo que un usuario real.
        c=self.client()
        response=c.post("/api/signup",json={"role":role,"university":1,"name":name,"email":f"{name}@example.org",
                    "password":"contraseña temporal de prueba","confirm":"contraseña temporal de prueba","phone":"573001234567" if role=="vendedor" else "","accepted":True})
        self.assertEqual(response.status_code,201,response.text)
        for flag in ["HttpOnly","Secure","SameSite=strict"]:
            self.assertIn(flag,response.headers["set-cookie"])
        token=self.verification.call_args.args[1]
        self.assertEqual(c.post('/api/email/verify',json={'token':token}).status_code,200)
        return c

class DirectoryTests(DirectoryCase):
    def test_access_and_session(self):
        # Cubre límites entre visitantes, compradores, propietarios y otros vendedores.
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
        # Los cambios del vendedor deben reflejarse tanto en filtros como en acceso a la foto.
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

    def test_photo_thumbnails_and_cache_permissions(self):
        # Comprueba tamaño, revalidación y acceso después de editar, pausar, ocultar o borrar.
        url=self.url+"/photo?thumb=true"
        full=self.guest.get(self.url+"/photo")
        small=self.guest.get(url)
        self.assertEqual(small.status_code,200)
        self.assertLess(len(small.content),len(full.content))
        with Image.open(io.BytesIO(small.content)) as image:
            self.assertLessEqual(max(image.size),480)
        headers={"If-None-Match":small.headers["etag"]}
        cached=self.guest.get(url,headers=headers)
        self.assertEqual(cached.status_code,304)
        self.assertEqual(cached.content,b"")
        self.assertEqual(cached.headers["cache-control"],"private, no-cache")
        # Simula una publicación antigua que todavía no tiene miniatura guardada.
        with db() as c:
            c.execute("UPDATE listings SET thumb=NULL WHERE id=?",(self.item,))
        self.assertEqual(self.guest.get(url).content,small.content)
        with db() as c:
            self.assertIsNotNone(c.execute("SELECT thumb FROM listings WHERE id=?",(self.item,)).fetchone()[0])
        replacement=base64.b64encode((ROOT/"web/assets/sample0.webp").read_bytes()).decode()
        self.assertEqual(self.seller.put(self.url,json={**self.offer,"photo":replacement}).status_code,200)
        changed=self.guest.get(url,headers=headers)
        self.assertEqual(changed.status_code,200)
        self.assertNotEqual(changed.headers["etag"],small.headers["etag"])
        headers={"If-None-Match":changed.headers["etag"]}
        self.seller.patch(self.url,json={"field":"paused","value":True})
        self.assertEqual(self.guest.get(url,headers=headers).status_code,404)
        self.assertEqual(self.seller.get(url,headers=headers).status_code,304)
        with db() as c:
            c.execute("UPDATE listings SET paused=0,hidden=1 WHERE id=?",(self.item,))
        self.assertEqual(self.guest.get(url,headers=headers).status_code,404)
        self.assertEqual(self.seller.get(url,headers=headers).status_code,304)
        self.seller.delete(self.url)
        self.assertEqual(self.guest.get(url,headers=headers).status_code,404)

    def test_versioned_static_cache_and_compression(self):
        # Solo las URLs con huella correcta deben recibir caché inmutable.
        import re
        html=self.guest.get("/")
        self.assertEqual(html.headers["cache-control"],"no-cache")
        urls=re.findall(r'/static/(?:app\.js|style\.css)\?v=[a-f0-9]+',html.text)
        self.assertEqual(len(urls),2)
        for url in urls:
            response=self.guest.get(url,headers={"Accept-Encoding":"gzip"})
            self.assertEqual(response.status_code,200)
            self.assertIn("immutable",response.headers["cache-control"])
            self.assertEqual(response.headers["content-encoding"],"gzip")
            unversioned=self.guest.get(url.split("?")[0])
            self.assertEqual(unversioned.headers["cache-control"],"no-cache")
            wrong=self.guest.get(url.split("?")[0]+"?v=old")
            self.assertEqual(wrong.headers["cache-control"],"no-cache")
        self.assertEqual(self.guest.get("/api/bootstrap").headers["cache-control"],"no-store")

    def test_favorites_restock_reviews(self):
        # Repetir stock=True no debe duplicar avisos y una reseña repetida debe actualizarse.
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
        # El rol de prueba se asigna en la base, no mediante el registro público.
        admin=self.account("comprador","equipo")
        with db() as c:
            c.execute("UPDATE users SET role='admin' WHERE email=?",("equipo@example.org",))
        from server.security import totp
        import time
        setup=admin.post('/api/mfa/setup',json={'password':'contraseña temporal de prueba'}).json()
        self.assertEqual(admin.post('/api/mfa/enable',json={'code':totp(setup['secret'],int(time.time())//30)}).status_code,200)
        added=admin.post("/api/admin/universities",json={"name":"Campus Oriente","city":"Acacías"})
        self.assertEqual(added.status_code,200)
        self.assertEqual(len(self.guest.get("/api/bootstrap").json()["universities"]),4)
        self.buyer.post(self.url+"/report",json={"reason":"Descripción inexacta"})
        rid=admin.get("/api/admin").json()[0]["id"]
        self.assertEqual(admin.put(f"/api/admin/reports/{rid}",json={"decision":"ocultar"}).status_code,200)
        self.assertEqual(self.guest.get(self.url).status_code,404)
        self.seller.patch(self.url,json={"field":"paused","value":False})
        self.assertEqual(self.guest.get(self.url).status_code,404)
        self.assertEqual(self.seller.get(self.url).json()["hidden"],1)

    def test_profile_photos_for_buyers_and_sellers(self):
        # Diferencia el avatar privado de la cuenta y el público de un emprendimiento.
        photo=base64.b64encode((ROOT/"web/assets/sample5.webp").read_bytes()).decode()
        seller=self.guest.get(self.url).json()["seller"]
        buyer_id=self.buyer.get("/api/bootstrap").json()["user"]["id"]
        self.assertEqual(self.guest.get("/api/profile/avatar").status_code,401)
        self.assertEqual(self.buyer.get("/api/profile/avatar").status_code,404)
        self.assertEqual(self.guest.get(f"/api/shops/{seller}/avatar").status_code,404)
        self.assertEqual(self.guest.get(f"/api/shops/{seller}").json()["avatar"],0)
        self.assertEqual(self.buyer.put("/api/profile/avatar",json={"photo":photo}).status_code,200)
        self.assertEqual(self.buyer.get("/api/bootstrap").json()["user"]["avatar"],1)
        avatar=self.buyer.get("/api/profile/avatar")
        self.assertEqual(avatar.status_code,200)
        self.assertEqual(avatar.headers["content-type"],"image/webp")
        with Image.open(io.BytesIO(avatar.content)) as image:
            self.assertEqual(image.size,(512,512))
        self.assertEqual(self.guest.get("/api/profile/avatar").status_code,401)
        self.assertEqual(self.guest.get(f"/api/shops/{buyer_id}/avatar").status_code,404)
        self.assertEqual(self.seller.put("/api/profile/avatar",json={"photo":photo}).status_code,200)
        self.assertEqual(self.seller.get("/api/bootstrap").json()["user"]["avatar"],1)
        self.assertEqual(self.guest.get(f"/api/shops/{seller}/avatar").status_code,200)
        self.assertEqual(self.guest.get(f"/api/shops/{seller}").json()["avatar"],1)
        self.assertEqual(self.seller.delete("/api/profile/avatar").status_code,200)
        self.assertEqual(self.seller.get("/api/profile/avatar").status_code,404)
        self.assertEqual(self.seller.get("/api/bootstrap").json()["user"]["avatar"],0)
        self.assertEqual(self.guest.get(f"/api/shops/{seller}/avatar").status_code,404)
        self.assertEqual(self.guest.get(f"/api/shops/{seller}").json()["avatar"],0)
        for bad in ["", "no es una imagen"]:
            self.assertEqual(self.buyer.put("/api/profile/avatar",json={"photo":bad}).status_code,422)
        self.assertEqual(self.guest.put("/api/profile/avatar",json={"photo":photo}).status_code,401)

    def test_rejects_invalid_data_and_cross_origin_forms(self):
        # Los errores rechazan escrituras inválidas sin devolver contraseñas en el mensaje.
        self.assertEqual(self.seller.post("/api/listings",json={**self.offer,"subject":""}).status_code,422)
        self.assertEqual(self.seller.post("/api/listings",json={**self.offer,"photo":"bad bytes"}).status_code,422)
        restricted=self.client()
        del restricted.headers["X-Emprende-Action"]
        self.assertEqual(restricted.post("/api/logout").status_code,403)
        payload={"role":"admin","university":1,"name":"administrador","email":"other@example.org","password":"privada de prueba","phone":"","accepted":True}
        denied=self.guest.post("/api/signup",json=payload)
        self.assertEqual(denied.status_code,422)
        self.assertNotIn(payload["password"],denied.text)

    @patch('server.app.mail_ready', return_value=True)
    @patch('server.app.send_reset')
    def test_password_recovery_one_use_and_revocation(self, send, ready):
        # Los decoradores sustituyen Gmail: ninguna prueba envía correo real.
        unknown=self.guest.post('/api/password/forgot',json={'email':'unknown@example.org'})
        send.assert_not_called()
        known=self.guest.post('/api/password/forgot',json={'email':'ana@example.org'})
        self.assertEqual(known.json(),unknown.json())
        token=send.call_args.args[1]
        with db() as c:
            self.assertNotEqual(c.execute('SELECT token FROM password_resets').fetchone()[0],token)
        payload={'token':token,'password':'mi nueva contraseña segura'}
        self.assertEqual(self.guest.post('/api/password/reset',json=payload).status_code,200)
        self.assertIsNone(self.buyer.get('/api/bootstrap').json()['user'])
        self.assertEqual(self.guest.post('/api/password/reset',json=payload).status_code,400)
        self.assertEqual(self.buyer.post('/api/login',json={'email':'ana@example.org','password':'contraseña temporal de prueba'}).status_code,401)
        self.assertEqual(self.buyer.post('/api/login',json={'email':'ana@example.org','password':payload['password']}).status_code,200)

    @patch('server.app.mail_ready', return_value=True)
    @patch('server.app.send_reset')
    def test_expired_reset_and_short_password(self, send, ready):
        # Fuerza el vencimiento en la base para comprobarlo sin esperar treinta minutos.
        self.guest.post('/api/password/forgot',json={'email':'ana@example.org'})
        token=send.call_args.args[1]
        self.assertEqual(self.guest.post('/api/password/reset',json={'token':token,'password':'short'}).status_code,422)
        with db() as c:
            c.execute('UPDATE password_resets SET expires=0')
        self.assertEqual(self.guest.post('/api/password/reset',json={'token':token,'password':'una contraseña nueva segura'}).status_code,400)

if __name__=="__main__":
    unittest.main()
