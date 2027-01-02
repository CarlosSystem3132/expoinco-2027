"""Imitación local de la topología del combo gratuito expoinco.pages.dev (docs/20).

Sirve el sitio y el panel compilados (`frontend/dist`) y reenvía `/v1/*` al backend,
exactamente igual que harán Cloudflare Pages + la función proxy, pero en un solo
puerto y un solo origen. Sirve para verificar la cookie de sesión del panel antes
de desplegar.

Uso:  python3 servidor_combo.py [puerto] [carpeta_dist] [url_api]
"""

import http.server
import json
import socketserver
import sys
import urllib.request
import os

PUERTO = int(sys.argv[1]) if len(sys.argv) > 1 else 4321
DIST = sys.argv[2] if len(sys.argv) > 2 else "frontend/dist"
API = (sys.argv[3] if len(sys.argv) > 3 else "http://localhost:8000").rstrip("/")

TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript",
    ".css": "text/css",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
    ".json": "application/json",
    ".pdf": "application/pdf",
    ".txt": "text/plain; charset=utf-8",
}


class Manejador(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def _proxy(self):
        destino = API + self.path
        largo = int(self.headers.get("Content-Length") or 0)
        cuerpo = self.rfile.read(largo) if largo else None
        peticion = urllib.request.Request(destino, data=cuerpo, method=self.command)
        for clave, valor in self.headers.items():
            if clave.lower() in ("host", "content-length", "connection"):
                continue
            peticion.add_header(clave, valor)
        try:
            with urllib.request.urlopen(peticion) as r:
                datos = r.read()
                self.send_response(r.status)
                for clave, valor in r.getheaders():
                    if clave.lower() in ("transfer-encoding", "connection", "content-length"):
                        continue
                    self.send_header(clave, valor)
                self.send_header("Content-Length", str(len(datos)))
                self.end_headers()
                self.wfile.write(datos)
        except urllib.error.HTTPError as e:
            datos = e.read()
            self.send_response(e.code)
            for clave, valor in e.headers.items():
                if clave.lower() in ("transfer-encoding", "connection", "content-length"):
                    continue
                self.send_header(clave, valor)
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)
        except Exception:
            datos = json.dumps({"codigo": "api_no_disponible", "mensaje": "La API no respondió."}).encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

    def _estatico(self):
        ruta = self.path.split("?")[0].split("#")[0]
        if ruta.endswith("/"):
            ruta += "index.html"
        archivo = os.path.normpath(os.path.join(DIST, ruta.lstrip("/")))
        if not archivo.startswith(os.path.normpath(DIST)):
            self.send_error(403)
            return
        if os.path.isdir(archivo):
            archivo = os.path.join(archivo, "index.html")
        if not os.path.exists(archivo):
            self.send_error(404)
            return
        with open(archivo, "rb") as f:
            datos = f.read()
        self.send_response(200)
        self.send_header("Content-Type", TIPOS.get(os.path.splitext(archivo)[1], "application/octet-stream"))
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(datos)

    def _atender(self):
        if self.path.startswith("/v1/"):
            self._proxy()
        else:
            self._estatico()

    def do_GET(self):
        self._atender()

    def do_HEAD(self):
        self._atender()

    def do_POST(self):
        self._atender()

    def do_PATCH(self):
        self._atender()

    def do_PUT(self):
        self._atender()

    def do_DELETE(self):
        self._atender()


if __name__ == "__main__":
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("127.0.0.1", PUERTO), Manejador) as srv:
        print(f"Combo local en http://localhost:{PUERTO}  (sitio: {DIST}, API: {API}/v1)")
        srv.serve_forever()
