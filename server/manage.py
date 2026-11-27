"""Operaciones locales del responsable del servidor."""
import argparse
from getpass import getpass  # Lee contraseñas sin mostrarlas en la terminal.
from .core import CATEGORIES, ROOT, VERSION, db, initialize, password_hash

# Datos ficticios: título, descripción, precio, índice de categoría y nombre del vendedor.
SAMPLES = [
    ("Lienzo circular", "Bolsa de lona cruda con estampado azul y asas largas.", 42000, 1, "Taller Índigo"),
    ("Rollos de canela", "Dos rollos recién horneados, con glaseado de vainilla.", 12000, 0, "Horno de Patio"),
    ("Argollas doradas", "Par de argollas pequeñas de acero con acabado dorado.", 28000, 2, "Línea Áurea"),
    ("Audífonos de diadema", "Audífonos inalámbricos con almohadillas acolchadas.", 89000, 3, "Nodo Sonoro"),
    ("Bitácora de dibujo", "Cuaderno anillado de hojas lisas para bocetos.", 19000, 4, "Papel de Taller"),
    ("Cálculo entre pares", "Acompañamiento individual para repasar derivadas con ejercicios.", 22000, 5, "Aula Abierta"),
]

def demo():
    """Carga ejemplos idempotentes: el correo único evita duplicar vendedores y ofertas."""
    initialize()
    with db() as c:
        campus=c.execute("SELECT id FROM universities ORDER BY id LIMIT 1").fetchone()[0]
        for i in reversed(range(len(SAMPLES))):
            # El orden invertido coloca la primera muestra entre las publicaciones recientes.
            title,desc,price,cat,name=SAMPLES[i]
            email=f"sample{i}@demo.invalid"
            cursor=c.execute("""INSERT OR IGNORE INTO users(email,name,password,role,university,phone,accepted,demo)
                VALUES(?,?,'!','vendedor',?,'',?,1)""",(email,name,campus,VERSION))
            if cursor.rowcount:
                # Solo se inserta la publicación cuando el vendedor de muestra es nuevo.
                c.execute("""INSERT INTO listings(seller,title,description,price,category,subject,mode,unit,stock,photo)
                    VALUES(?,?,?,?,?,?,?,?,?,?)""",(cursor.lastrowid,title,desc,price,CATEGORIES[cat],"Cálculo I" if cat==5 else "",
                    "Virtual" if cat==5 else "","hora" if cat==5 else "",i!=3,(ROOT/f"web/assets/sample{i}.webp").read_bytes()))

def admin():
    """Crea el rol administrativo desde consola, fuera del registro público."""
    initialize()
    name=input("Nombre: ").strip()
    email=input("Correo: ").strip().casefold()
    password=getpass("Contraseña (mínimo 12 caracteres): ")
    if len(password)<12 or not name or "@" not in email:
        raise SystemExit("Datos no válidos.")
    with db() as c:
        c.execute("""INSERT INTO users(name,email,password,role,university,phone,accepted)
            VALUES(?,?,?,'admin',(SELECT min(id) FROM universities),'',?)""",(name,email,password_hash(password),VERSION))

def reset_users():
    """Restablecimiento explícito y destructivo; nunca se ejecuta al iniciar el servidor."""
    initialize()
    with db() as c:
        count = c.execute("SELECT count(*) FROM users").fetchone()[0]
        for table in ['auth_tokens', 'auth_recovery', 'drafts', 'creation_requests', 'password_resets', 'sessions', 'favorites', 'reviews', 'reports', 'notices', 'listings', 'users', 'attempts']:
            # Se eliminan primero las tablas dependientes para respetar sus claves foráneas.
            c.execute('DELETE FROM '+table)
    print(f'{count} usuarios eliminados, junto con sus publicaciones y datos asociados.')

if __name__=="__main__":
    # Este bloque solo se ejecuta con python -m server.manage, no al importar el módulo.
    parser=argparse.ArgumentParser()
    parser.add_argument("command",choices=["init","demo","admin","reset-users"])
    args=parser.parse_args()
    {"init":initialize,"demo":demo,"admin":admin,"reset-users":reset_users}[args.command]()
