# Dal PC dell'ufficio: il servizio sulla 8631, il gestionale, e una porta che nessuno usa
# (28: il firewall scarta, 7: rifiutata, quindi il firewall l'ha lasciata passare).
curl -s -m 2 -o /dev/null http://gestionale:8631/ && echo "stampe: si" || echo "stampe: no"
curl -s -m 5 -o /dev/null http://gestionale/ && echo "gestionale: si" || echo "gestionale: no"
curl -s -m 2 -o /dev/null http://gestionale:5999/
echo "porta non usata: $?"
