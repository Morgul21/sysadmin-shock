code="E-$(rnd 1000 9999)"
unit fatture "/bin/sh -c 'echo \"lettura della configurazione\"; echo \"ERRORE $code: numerazione delle fatture non valida\"; exit 1'"
systemctl start fatture
wait_failed fatture
save codice "$(echo "$code" | tr 'A-Z' 'a-z')"
