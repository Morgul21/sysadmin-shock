systemctl is-active -q stampe || fail "il servizio stampe non è attivo: $(systemctl is-active stampe || true)"
pass "il servizio stampe è attivo"
