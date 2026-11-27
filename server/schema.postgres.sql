-- Esquema persistente de producción para PostgreSQL.
-- SERIAL genera identificadores y BYTEA almacena los bytes de fotos y avatares.
-- Las claves foráneas conservan relaciones entre cuentas, publicaciones y actividad.
-- Los estados booleanos se representan como INTEGER para compartir consultas con SQLite.
-- La columna thumb se agrega desde core.initialize a instalaciones nuevas y anteriores.
--
-- universities y users: universidades, cuentas, roles y perfil del emprendimiento.
-- sessions: tokens con hash, usuario autenticado y vencimiento Unix.
-- listings: productos y servicios, imagen, stock y visibilidad.
-- favorites: relación única entre usuario y publicación guardada.
-- reviews: valoración única de cada usuario para un vendedor.
-- reports: motivos y estado de moderación, sin duplicar usuario/publicación.
-- notices: avisos de reposición dirigidos a usuarios concretos.
-- attempts: ventanas y contadores del límite de autenticación.
-- password_resets: recuperación mediante tokens de un solo uso.
CREATE TABLE IF NOT EXISTS universities(id SERIAL PRIMARY KEY, name TEXT NOT NULL UNIQUE, city TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS users(id SERIAL PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('comprador','vendedor','admin')), university INTEGER NOT NULL REFERENCES universities, phone TEXT NOT NULL, accepted TEXT NOT NULL, demo INTEGER NOT NULL DEFAULT 0, avatar BYTEA);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, "user" INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, expires BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS listings(id SERIAL PRIMARY KEY, seller INTEGER NOT NULL REFERENCES users, title TEXT NOT NULL, description TEXT NOT NULL, price INTEGER NOT NULL CHECK(price>=0), category TEXT NOT NULL, subject TEXT NOT NULL, mode TEXT NOT NULL, unit TEXT NOT NULL, stock INTEGER NOT NULL, paused INTEGER NOT NULL DEFAULT 0, hidden INTEGER NOT NULL DEFAULT 0, photo BYTEA NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP::text);
CREATE TABLE IF NOT EXISTS favorites("user" INTEGER REFERENCES users, listing INTEGER REFERENCES listings ON DELETE CASCADE, PRIMARY KEY("user",listing));
CREATE TABLE IF NOT EXISTS reviews("user" INTEGER REFERENCES users, seller INTEGER REFERENCES users, stars INTEGER NOT NULL CHECK(stars BETWEEN 1 AND 5), body TEXT NOT NULL, created TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY("user",seller));
CREATE TABLE IF NOT EXISTS reports(id SERIAL PRIMARY KEY, "user" INTEGER REFERENCES users, listing INTEGER REFERENCES listings ON DELETE CASCADE, reason TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'pendiente', UNIQUE("user",listing));
CREATE TABLE IF NOT EXISTS notices(id SERIAL PRIMARY KEY, "user" INTEGER REFERENCES users, listing INTEGER REFERENCES listings ON DELETE CASCADE, title TEXT NOT NULL, seen INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP::text);
-- Los índices evitan recorrer todas las filas en consultas frecuentes por propietario.
CREATE INDEX IF NOT EXISTS notices_user ON notices("user",id);
CREATE INDEX IF NOT EXISTS listings_seller ON listings(seller);
CREATE TABLE IF NOT EXISTS attempts(key TEXT PRIMARY KEY, count INTEGER NOT NULL, until BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS password_resets(token TEXT PRIMARY KEY, "user" INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, expires BIGINT NOT NULL);
-- No se conceden políticas públicas al navegador en Supabase.
-- FastAPI accede con la conexión privada del servidor y valida los permisos de la aplicación.
ALTER TABLE universities ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE listings ENABLE ROW LEVEL SECURITY;
ALTER TABLE favorites ENABLE ROW LEVEL SECURITY;
ALTER TABLE reviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE notices ENABLE ROW LEVEL SECURITY;
ALTER TABLE attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE password_resets ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS auth_tokens(token TEXT PRIMARY KEY, "user" INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, kind TEXT NOT NULL, expires BIGINT NOT NULL, payload TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS auth_recovery("user" INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, code TEXT NOT NULL, PRIMARY KEY("user",code));
CREATE TABLE IF NOT EXISTS drafts("user" INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, slot TEXT NOT NULL, payload TEXT NOT NULL, updated BIGINT NOT NULL, PRIMARY KEY("user",slot));
CREATE TABLE IF NOT EXISTS creation_requests("user" INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, key TEXT NOT NULL, fingerprint TEXT NOT NULL, listing INTEGER REFERENCES listings ON DELETE SET NULL, expires BIGINT NOT NULL, PRIMARY KEY("user",key));
ALTER TABLE auth_tokens ENABLE ROW LEVEL SECURITY;
ALTER TABLE auth_recovery ENABLE ROW LEVEL SECURITY;
ALTER TABLE drafts ENABLE ROW LEVEL SECURITY;
ALTER TABLE creation_requests ENABLE ROW LEVEL SECURITY;
