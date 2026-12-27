"""L'archivio degli ordini: a ogni connessione risponde con una riga e chiude."""

import socketserver


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.sendall("ordini aperti: 12\n".encode())


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True


with Server(("0.0.0.0", 9000), Handler) as server:
    server.serve_forever()
