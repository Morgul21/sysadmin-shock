# Lanciato sul PC dell'ufficio prima di ogni check della macchina con i servizi: com'è il server visto da fuori.
# Riprova per qualche secondo: un servizio appena riavviato può non essere ancora pronto.
end=$(( $(date +%s) + 5 ))
while :; do
    web=$(curl -sS -m 5 -w ' (HTTP %{http_code})' http://gestionale/ 2>&1 | tr '\n' ' ')
    case "$web" in *"(HTTP 200)") break ;; esac
    [ "$(date +%s)" -lt "$end" ] || break
    sleep 0.5
done
echo "web: $web"
# Una porta su cui non ascolta nessuno: se il firewall filtra, il tentativo scade (28) invece di essere rifiutato (7).
curl -s -m 2 http://gestionale:5999/ > /dev/null 2>&1
echo "porta non usata: $?"
