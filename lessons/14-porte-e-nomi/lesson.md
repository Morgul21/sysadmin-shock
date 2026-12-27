"Il sito non si apre" può voler dire molte cose. Per capire quale, segui la strada che fa una richiesta:
un **nome** diventa un **indirizzo**, all'indirizzo c'è un computer, sul computer c'è una **porta**, e
dietro la porta un programma in ascolto. Basta che manchi un pezzo.

## Dal nome all'indirizzo

I computer si cercano per numero, l'**indirizzo IP** (es. `10.77.7.20`). I nomi servono a noi.

- `getent hosts archivio` dice quale indirizzo usa questo server per quel nome
- i nomi scritti a mano stanno in `/etc/hosts`: prima l'indirizzo, poi il nome
- di solito gli altri li sa un server DNS; qui non c'è, quindi conta solo il file

## ss: chi ascolta, e dove

`ss -tlnp` elenca le porte su cui qualcuno è in ascolto (`t` TCP, `l` in ascolto, `n` numeri al posto
dei nomi, `p` quale processo). Guarda la colonna `Local Address:Port`:

- `0.0.0.0:80`: la porta 80, per chiunque
- `127.0.0.1:8080`: la porta 8080, ma **solo da questo computer**. Va bene per i programmi interni, non
  per quelli che devono usare gli altri

## curl: provare una richiesta

- `curl http://localhost/` fa quello che fa un browser, e mostra la risposta
- `curl -i` aggiunge le intestazioni, con il codice: `200` va bene, `404` la pagina non c'è, `502` nginx
  risponde ma il programma dietro no
- `nc -zv archivio 9000` prova solo se una porta si apre, anche quando non è un sito

## Provare da un altro computer

Su un server spesso "a me funziona" perché lo provi da lì. Qui c'è anche il PC dell'ufficio:
`ssh ufficio` seguito da un comando lo esegue là. Il modo in cui fallisce dice già molto:

- **connessione rifiutata**, subito: il computer c'è, ma su quella porta non ascolta nessuno
- **attesa e poi timeout**: qualcuno scarta i pacchetti, quasi sempre un firewall, o il computer non c'è

```prova
getent hosts archivio
cat /etc/hosts
ss -tlnp
curl -i http://localhost/
nc -zv archivio 9000
ssh ufficio curl -sS http://gestionale/
```
