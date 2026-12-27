systemctl is-enabled -q stampe || fail "al prossimo avvio del server stampe non parte: $(systemctl is-enabled stampe || true)"
systemctl is-active -q stampe || fail "stampe ora parte da solo all'avvio, ma adesso è fermo"
pass "stampe gira adesso e ripartirà da solo"
