"""Arranca el directorio en la interfaz local para desarrollo."""
import argparse
import os
import uvicorn

from server.manage import demo

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="Agregar seis publicaciones ilustrativas.")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.demo:
        demo()
    os.environ["EU_DEV_HTTP"] = "1"
    uvicorn.run("server.app:app", host="127.0.0.1", port=args.port)
