-- Esquema de desarrollo local para SQLite.
-- IF NOT EXISTS permite repetir la inicialización sin recrear tablas existentes.
-- PRIMARY KEY identifica registros y UNIQUE evita duplicados del dominio.
-- REFERENCES mantiene relaciones y ON DELETE CASCADE limpia datos dependientes.
-- Las imágenes usan BLOB porque se conservan como bytes dentro de la base.
-- La columna thumb se incorpora en core.initialize para admitir bases antiguas.
--
-- universities: universidades disponibles para cuentas y filtros.
-- users: credenciales con hash, rol, perfil, universidad y aceptación legal.
-- sessions: hash del token, propietario y fecha de vencimiento en segundos Unix.
-- listings: oferta del vendedor con campos comerciales, académicos y foto.
-- favorites: relación usuario/publicación, única por su clave compuesta.
-- reviews: una reseña por usuario y vendedor, con puntuación entre 1 y 5.
-- reports: un reporte por usuario y publicación, con estado de moderación.
-- notices: avisos de reposición y marca de lectura de cada destinatario.
-- attempts: contador temporal de intentos por clave de IP o correo.
-- password_resets: hashes de enlaces de recuperación de un solo uso.
--
-- WAL permite que lectores y un escritor progresen con menos interferencia.
-- Puede producir archivos -wal y -shm junto al archivo SQLite principal.
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS universities(id INTEGER PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE, city TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('comprador','vendedor','admin')), university INTEGER NOT NULL REFERENCES universities, phone TEXT NOT NULL, accepted TEXT NOT NULL, demo INTEGER NOT NULL DEFAULT 0, avatar BLOB);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS listings(id INTEGER PRIMARY KEY AUTOINCREMENT, seller INTEGER NOT NULL REFERENCES users, title TEXT NOT NULL, description TEXT NOT NULL, price INTEGER NOT NULL CHECK(price>=0), category TEXT NOT NULL, subject TEXT NOT NULL, mode TEXT NOT NULL, unit TEXT NOT NULL, stock INTEGER NOT NULL, paused INTEGER NOT NULL DEFAULT 0, hidden INTEGER NOT NULL DEFAULT 0, photo BLOB NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS favorites(user INTEGER REFERENCES users, listing INTEGER REFERENCES listings ON DELETE CASCADE, PRIMARY KEY(user,listing));
CREATE TABLE IF NOT EXISTS reviews(user INTEGER REFERENCES users, seller INTEGER REFERENCES users, stars INTEGER NOT NULL CHECK(stars BETWEEN 1 AND 5), body TEXT NOT NULL, PRIMARY KEY(user,seller));
CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY, user INTEGER REFERENCES users, listing INTEGER REFERENCES listings ON DELETE CASCADE, reason TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'pendiente', UNIQUE(user,listing));
CREATE TABLE IF NOT EXISTS notices(id INTEGER PRIMARY KEY, user INTEGER REFERENCES users, listing INTEGER REFERENCES listings ON DELETE CASCADE, title TEXT NOT NULL, seen INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
-- Estos índices aceleran la bandeja por usuario y el listado de cada vendedor.
CREATE INDEX IF NOT EXISTS notices_user ON notices(user,id);
CREATE INDEX IF NOT EXISTS listings_seller ON listings(seller);
CREATE TABLE IF NOT EXISTS attempts(key TEXT PRIMARY KEY, count INTEGER NOT NULL, until INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS password_resets(token TEXT PRIMARY KEY, user INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS auth_tokens(token TEXT PRIMARY KEY, user INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, kind TEXT NOT NULL, expires BIGINT NOT NULL, payload TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS auth_recovery(user INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, code TEXT NOT NULL, PRIMARY KEY(user,code));
CREATE TABLE IF NOT EXISTS drafts(user INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, slot TEXT NOT NULL, payload TEXT NOT NULL, updated BIGINT NOT NULL, PRIMARY KEY(user,slot));
CREATE TABLE IF NOT EXISTS creation_requests(user INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, key TEXT NOT NULL, fingerprint TEXT NOT NULL, listing INTEGER REFERENCES listings ON DELETE SET NULL, expires BIGINT NOT NULL, PRIMARY KEY(user,key));
