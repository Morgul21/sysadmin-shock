ANSWER=${ANSWER%.service}
expect_answer "$(saved fallito)"
pass "$(saved fallito) è l'unico servizio fallito"
