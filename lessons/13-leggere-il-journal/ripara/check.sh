[ "$(sha256sum /opt/scansioni.sh)" = "$(saved hash)" ] || fail "il programma /opt/scansioni.sh non andava cambiato"
[ -d "$(saved cartella)" ] || fail "al servizio manca ancora quello che cerca: rileggi i suoi messaggi"
systemctl is-active -q scansioni || fail "la cartella ora c'è, ma il servizio scansioni non è attivo"
pass "scansioni ha trovato la sua cartella ed è attivo"
