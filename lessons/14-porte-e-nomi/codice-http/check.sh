code=$(curl -s -o /dev/null -w '%{http_code}' http://localhost/magazzino)
expect_answer "$code"
pass "la pagina risponde $code"
