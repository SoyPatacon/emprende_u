"""Arranca el directorio en la interfaz local para desarrollo."""
import argparse
import os  # Habilita la excepción local de cookies sobre HTTP.
import uvicorn  # Servidor ASGI que ejecuta la aplicación FastAPI.

from server.manage import demo

if __name__ == "__main__":
    # Importar este archivo no arranca el servidor: solo su ejecución como programa.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="Agregar seis publicaciones ilustrativas.")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.demo:
        # Agrega datos de demostración antes de atender peticiones.
        demo()
    os.environ["EU_DEV_HTTP"] = "1"  # El servidor local escucha únicamente en loopback.
    # server.app:app identifica el objeto app definido dentro del paquete server.
    uvicorn.run("server.app:app", host="127.0.0.1", port=args.port)
