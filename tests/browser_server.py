"""Servidor exclusivo para pruebas de navegador con base temporal y correo simulado."""
import os
import sys


if __name__ == '__main__':
    # Debe configurarse antes de importar la app para no tocar la base del proyecto.
    os.environ.update(DATABASE_URL='', RENDER='', EU_DATABASE=sys.argv[1], EU_DEV_HTTP='1')
    from cryptography.fernet import Fernet
    os.environ['EU_MFA_KEY'] = Fernet.generate_key().decode()
    from server import security
    from server.app import app
    from server.core import db, initialize, password_hash
    import uvicorn

    security.mail_ready = lambda: True
    security.send_verification = lambda email, token: None
    initialize()
    with db() as c:
        for name, role in [('seller','vendedor'),('admin','admin')]:
            c.execute("""INSERT INTO users(name,email,password,role,university,phone,accepted,email_verified)
                VALUES(?,?,?,?,1,'573001234567','1.1',1)""",
                (name,name+'@example.org',password_hash('contraseña de prueba navegador'),role))
    uvicorn.run(app,host='127.0.0.1',port=int(sys.argv[2]),log_level='error')
