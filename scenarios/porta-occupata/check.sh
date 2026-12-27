baseline
# La copia di prova può restare, ma non sulla porta del gestionale vero: al riavvio se la contenderebbero.
if systemctl is-enabled -q gestionale-prova 2>/dev/null && grep -q 8080 /opt/prova/prova.py; then
    fail "il gestionale va, ma la copia di prova riparte con il server e usa la stessa porta"
fi
pass "risponde il gestionale vero, e la copia di prova non gli ruba più la porta"
