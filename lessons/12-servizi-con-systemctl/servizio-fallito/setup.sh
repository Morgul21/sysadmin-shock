bad=$(pick stampe backup-notte sincronizza report)
for name in stampe backup-notte sincronizza report; do
    if [ "$name" = "$bad" ]; then
        unit "$name" "/bin/sh -c 'echo \"ERRORE: disco di rete non trovato\"; exit 1'"
    else
        unit "$name" "/usr/bin/sleep infinity"
    fi
    systemctl start "$name"
done
wait_failed "$bad"
save fallito "$bad"
