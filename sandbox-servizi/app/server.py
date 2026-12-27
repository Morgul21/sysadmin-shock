"""Il gestionale web: a ogni richiesta chiede gli ordini all'archivio e li mostra.

Legge porta e indirizzo dell'archivio da /etc/gestionale/web.conf. Gli errori finiscono nel journal.
"""

import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CONF = "/etc/gestionale/web.conf"


def load_conf():
    conf = {}
    with open(CONF, encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line and not line.startswith("#"):
                key, _, value = line.partition("=")
                conf[key.strip()] = value.strip()
    return conf


conf = load_conf()
archive = (conf["ARCHIVIO_HOST"], int(conf["ARCHIVIO_PORT"]))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            with socket.create_connection(archive, timeout=2) as conn:
                status, text = 200, "Gestionale: " + conn.makefile(encoding="utf-8").readline().strip()
        except OSError as exc:
            status, text = 503, "Gestionale: archivio non raggiungibile"
            print(f"ERRORE archivio {archive[0]}:{archive[1]} non raggiungibile: {exc}", flush=True)
        body = (text + "\n").encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


address = (conf.get("LISTEN", "127.0.0.1"), int(conf["PORT"]))
try:
    server = ThreadingHTTPServer(address, Handler)
except OSError as exc:
    sys.exit(f"ERRORE impossibile ascoltare su {address[0]}:{address[1]}: {exc.strerror}")
print(f"gestionale web in ascolto su {address[0]}:{address[1]}", flush=True)
server.serve_forever()
