"""Regresiones de seguridad: límites, tokens, propiedad, restauración y 2FA."""
import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from fastapi import HTTPException

from tests.test_directory import DirectoryCase
from server.core import db, digest, initialize
from server.security import totp


class SecurityTests(DirectoryCase):
    def test_five_failures_expiry_and_success_reset(self):
        payload={'email':'ANA@example.org','password':'incorrecta'}
        for _ in range(5):
            self.assertEqual(self.guest.post('/api/login',json=payload).status_code,401)
        blocked=self.guest.post('/api/login',json={**payload,'password':'contraseña temporal de prueba'})
        self.assertEqual(blocked.status_code,429)
        self.assertGreater(int(blocked.headers['Retry-After']),0)
        # Recuperación y registro no comparten el contador de acceso.
        with patch('server.app.mail_ready',return_value=True),patch('server.app.send_reset'):
            self.assertEqual(self.guest.post('/api/password/forgot',json={'email':payload['email']}).status_code,200)
        with db() as c:
            c.execute('UPDATE attempts SET until=0')
        self.assertEqual(self.guest.post('/api/login',json={**payload,'password':'contraseña temporal de prueba'}).status_code,200)
        for _ in range(4):
            self.assertEqual(self.guest.post('/api/login',json=payload).status_code,401)
        self.assertEqual(self.guest.post('/api/login',json={**payload,'password':'contraseña temporal de prueba'}).status_code,200)
        self.assertEqual(self.guest.post('/api/login',json=payload).status_code,401)

    def test_parallel_attempts_are_limited(self):
        def attempt(_):
            return self.guest.post('/api/login',json={'email':'nobody@example.org','password':'incorrecta'}).status_code
        with ThreadPoolExecutor(max_workers=6) as workers:
            codes=list(workers.map(attempt,range(6)))
        self.assertEqual(codes.count(401),5)
        self.assertEqual(codes.count(429),1)

    def test_confirmation_verification_expiry_and_delivery_failure(self):
        payload={'email':'new@example.org','password':'contraseña temporal de prueba','confirm':'otra contraseña diferente',
                 'name':'Nuevo','role':'vendedor','phone':'573001234567','university':1,'accepted':True}
        self.assertEqual(self.guest.post('/api/signup',json=payload).status_code,422)
        payload['confirm']=payload['password']
        with patch('server.security.send_verification',side_effect=HTTPException(503,'Sin correo')):
            self.assertEqual(self.guest.post('/api/signup',json=payload).status_code,503)
        with db() as c:
            self.assertIsNone(c.execute('SELECT id FROM users WHERE email=?',(payload['email'],)).fetchone())
        self.assertEqual(self.guest.post('/api/signup',json=payload).status_code,201)
        old=self.verification.call_args.args[1]
        self.assertEqual(self.guest.post('/api/listings',json=self.offer).status_code,403)
        self.assertEqual(self.guest.post('/api/email/resend').status_code,200)
        token=self.verification.call_args.args[1]
        self.assertEqual(self.guest.post('/api/email/verify',json={'token':old}).status_code,400)
        with db() as c:
            self.assertIsNotNone(c.execute('SELECT token FROM auth_tokens WHERE token=?',(digest(token),)).fetchone())
        self.assertEqual(self.guest.post('/api/email/verify',json={'token':token}).status_code,200)
        self.assertEqual(self.guest.post('/api/email/verify',json={'token':token}).status_code,400)
        self.assertEqual(self.guest.post('/api/listings',json=self.offer).status_code,201)
        with db() as c:
            c.execute('UPDATE users SET email_verified=0 WHERE email=?',(payload['email'],))
        self.guest.post('/api/email/resend')
        token=self.verification.call_args.args[1]
        with db() as c:
            c.execute("UPDATE auth_tokens SET expires=0 WHERE kind='verify'")
        self.assertEqual(self.guest.post('/api/email/verify',json={'token':token}).status_code,400)

    def test_session_ownership_and_revoke_all(self):
        self.guest.post('/api/login',json={'email':'ana@example.org','password':'contraseña temporal de prueba'})
        sessions=self.buyer.get('/api/sessions').json()
        self.assertEqual(len(sessions),2)
        self.assertEqual(sum(s['current'] for s in sessions),1)
        self.assertNotIn('token',sessions[0])
        self.assertEqual(self.seller.delete('/api/sessions/'+sessions[0]['id']).status_code,404)
        other=next(s for s in sessions if not s['current'])
        self.assertEqual(self.buyer.delete('/api/sessions/'+other['id']).status_code,200)
        self.assertIsNone(self.guest.get('/api/bootstrap').json()['user'])
        self.assertEqual(self.buyer.post('/api/sessions/revoke-all').status_code,200)
        self.assertIsNone(self.buyer.get('/api/bootstrap').json()['user'])

    def test_trash_visibility_ownership_expiry_and_moderation(self):
        self.buyer.put(self.url+'/favorite',json={'value':True})
        with db() as c:
            c.execute('UPDATE listings SET hidden=1 WHERE id=?',(self.item,))
        self.seller.delete(self.url)
        self.assertEqual(self.seller.get(self.url).status_code,404)
        self.assertEqual(self.seller.get(self.url+'/photo').status_code,404)
        self.assertEqual(self.guest.get('/api/listings').json()['items'],[])
        self.assertEqual(self.buyer.get('/api/listings?scope=favorites').json()['items'],[])
        other=self.account('vendedor','other')
        self.assertEqual(other.post(f'/api/trash/{self.item}/restore').status_code,404)
        self.assertEqual(self.seller.post(f'/api/trash/{self.item}/restore').status_code,200)
        self.assertEqual(self.seller.get(self.url).json()['hidden'],1)
        self.assertEqual(self.guest.get(self.url).status_code,404)
        self.seller.delete(self.url)
        with db() as c:
            c.execute('UPDATE listings SET deleted_at=unixepoch()-604801 WHERE id=?',(self.item,))
        self.assertEqual(self.seller.post(f'/api/trash/{self.item}/restore').status_code,404)
        self.assertEqual(self.seller.get('/api/trash').json(),[])
        with db() as c:
            self.assertIsNone(c.execute('SELECT id FROM listings WHERE id=?',(self.item,)).fetchone())
            self.assertEqual(c.execute('SELECT count(*) FROM favorites').fetchone()[0],0)

    def test_drafts_and_idempotent_create(self):
        draft={'title':'Borrador','price':'','description':'Sin terminar'}
        self.assertEqual(self.seller.put('/api/drafts/new',json=draft).status_code,200)
        self.assertEqual(self.buyer.get('/api/drafts').status_code,403)
        other=self.account('vendedor','other')
        self.assertIsNone(other.get('/api/drafts/new').json())
        self.assertEqual(other.put(f'/api/drafts/{self.item}',json=draft).status_code,403)
        self.assertEqual(self.seller.get('/api/drafts/new').json()['title'],draft['title'])
        payload={**self.offer,'request_id':'retry-safe-creation'}
        def create(_):
            return self.seller.post('/api/listings',json=payload)
        with ThreadPoolExecutor(max_workers=2) as workers:
            results=list(workers.map(create,range(2)))
        self.assertTrue(all(r.status_code==201 for r in results),[r.text for r in results])
        self.assertEqual(results[0].json(),results[1].json())
        self.assertEqual(len(self.seller.get('/api/listings?scope=mine').json()['items']),2)
        self.assertEqual(self.seller.get('/api/drafts').json(),[])
        self.assertEqual(self.seller.post('/api/listings',json={**payload,'title':'Distinto'}).status_code,409)

    def test_admin_mfa_encryption_challenges_replay_and_recovery(self):
        with db() as c:
            c.execute("UPDATE users SET role='admin' WHERE email='ana@example.org'")
        self.assertEqual(self.buyer.get('/api/admin').status_code,403)
        setup=self.buyer.post('/api/mfa/setup',json={'password':'contraseña temporal de prueba'}).json()
        step=int(time.time())//30
        enabled=self.buyer.post('/api/mfa/enable',json={'code':totp(setup['secret'],step)})
        self.assertEqual(enabled.status_code,200,enabled.text)
        recovery=enabled.json()['recovery_codes']
        with db() as c:
            row=c.execute("SELECT mfa_secret FROM users WHERE email='ana@example.org'").fetchone()
            self.assertNotEqual(row[0],setup['secret'])
            self.assertIsNone(c.execute('SELECT code FROM auth_recovery WHERE code=?',(recovery[0],)).fetchone())
        self.assertEqual(self.buyer.get('/api/admin').status_code,200)
        login=self.guest.post('/api/login',json={'email':'ana@example.org','password':'contraseña temporal de prueba'}).json()
        self.assertTrue(login['mfa_required'])
        self.assertIsNone(self.guest.get('/api/bootstrap').json()['user'])
        self.assertEqual(self.guest.post('/api/mfa/login',json={'token':login['token'],'code':totp(setup['secret'],step)}).status_code,401)
        result=self.guest.post('/api/mfa/login',json={'token':login['token'],'code':recovery[0]})
        self.assertEqual(result.status_code,200,result.text)
        self.assertEqual(self.guest.get('/api/admin').status_code,200)
        self.assertEqual(self.guest.post('/api/mfa/login',json={'token':login['token'],'code':recovery[1]}).status_code,400)
        login=self.guest.post('/api/login',json={'email':'ana@example.org','password':'contraseña temporal de prueba'}).json()
        self.assertEqual(self.guest.post('/api/mfa/login',json={'token':login['token'],'code':recovery[0]}).status_code,401)
        with db() as c:
            c.execute("UPDATE auth_tokens SET expires=0 WHERE kind='mfa-login'")
        self.assertEqual(self.guest.post('/api/mfa/login',json={'token':login['token'],'code':recovery[1]}).status_code,400)

    def test_initialization_is_repeatable(self):
        initialize()
        initialize()
        self.assertEqual(self.guest.get(self.url).status_code,200)
        self.assertIsNotNone(self.seller.get('/api/bootstrap').json()['user'])

    def test_migration_preserves_legacy_accounts_and_sessions(self):
        with db() as c:
            for table,columns in {'users':['email_verified','mfa_secret','mfa_last'],
                                  'sessions':['id','agent','created','mfa'],
                                  'listings':['deleted_at']}.items():
                for column in columns:
                    c.execute(f'ALTER TABLE {table} DROP COLUMN {column}')
        initialize()
        user=self.seller.get('/api/bootstrap').json()['user']
        self.assertEqual(user['email'],'taller@example.org')
        self.assertEqual(user['email_verified'],0)
        sessions=self.seller.get('/api/sessions').json()
        self.assertTrue(sessions[0]['id'])
        self.assertEqual(self.guest.get(self.url).status_code,200)
