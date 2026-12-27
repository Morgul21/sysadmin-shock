baseline
out=$(nft list chain inet filter output 2>/dev/null) || fail "la catena output del firewall non c'è più"
echo "$out" | grep -q 'policy drop' && ! echo "$out" | grep -Eq '^[[:space:]]*(counter .*)?accept' \
    || fail "il server può di nuovo collegarsi dappertutto (correzione eccessiva)"
saved_rule 'dport[^;]*\b9000\b|daddr[^;]*\b(10\.77\.7\.20|archivio|ufficio)\b'
pass "il gestionale raggiunge l'archivio, e il resto in uscita rimane bloccato"
