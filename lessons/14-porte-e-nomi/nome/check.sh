found=$(getent hosts stampante | awk '{print $1}')
[ -n "$found" ] || fail "il nome stampante non porta a nessun indirizzo"
[ "$found" = "$(saved ip)" ] || fail "stampante porta a $found invece che a $(saved ip)"
for name in gestionale archivio ufficio; do
    getent hosts "$name" > /dev/null || fail "il nome $name non funziona più"
done
pass "stampante porta a $found, e gli altri nomi funzionano ancora"
