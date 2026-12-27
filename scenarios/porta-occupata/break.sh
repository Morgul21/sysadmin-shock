# Una copia di prova del gestionale, rimasta accesa e abilitata, usa la stessa porta di quello vero.
mkdir -p /opt/prova
cat > /opt/prova/prova.py <<'EOF'
"""Copia di prova del gestionale, con l'archivio vuoto."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"Gestionale AMBIENTE DI PROVA: ordini aperti: 0\n"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


ThreadingHTTPServer(("127.0.0.1", 8080), Handler).serve_forever()
EOF
cat > /etc/systemd/system/gestionale-prova.service <<'EOF'
[Unit]
Description=Gestionale, ambiente di prova

[Service]
User=app
ExecStart=/usr/bin/python3 /opt/prova/prova.py

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl stop gestionale-web
systemctl enable --now gestionale-prova
for _ in $(seq 40); do
    curl -s http://127.0.0.1:8080/ | grep -q PROVA && break
    sleep 0.1
done
systemctl start gestionale-web
for _ in $(seq 40); do
    systemctl is-failed -q gestionale-web && exit 0
    sleep 0.1
done
echo "il gestionale vero è partito lo stesso" >&2
exit 1
