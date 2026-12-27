expect_answer "$(journalctl -u spedizioni -o cat --no-pager | grep -c ERRORE)"
pass "sono i messaggi di spedizioni che contengono ERRORE"
