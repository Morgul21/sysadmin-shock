pid=$(systemctl show -p MainPID --value stampe)
port=$(ss -Htlnp | grep "pid=$pid," | awk '{print $4}' | sed 's/.*://' | head -1)
[ -n "$port" ] || fail "il servizio stampe non è più in ascolto: riavvia l'esercizio"
expect_answer "$port"
pass "stampe ascolta sulla porta $port"
