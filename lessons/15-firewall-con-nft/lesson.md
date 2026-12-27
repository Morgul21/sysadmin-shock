Un **firewall** decide quali collegamenti possono passare. Su Debian lo fa `nftables`, e il comando è
`nft`. L'idea è quella di un portiere con una lista: chi è sulla lista entra, gli altri no.

## Leggere le regole

`nft list ruleset` mostra quelle attive. Sono divise in **catene**:

- `input`: chi si collega **a questo server**
- `output`: i collegamenti che partono **da questo server**

Dentro una catena le regole si leggono dall'alto: la prima che corrisponde decide. Se non corrisponde
nessuna, vale la `policy`:

- `policy drop`: scarta in silenzio. Chi prova resta in attesa finché si stufa
- `policy accept`: lascia passare

Una regola come `tcp dport 80 accept` dice: se qualcuno vuole la porta 80, passa. Quella con
`established,related` lascia passare le risposte ai collegamenti già aperti, e non va tolta.

## Cambiarle

Le regole attive e il file sono due cose distinte, come per i servizi "adesso" e "al prossimo avvio":

- `/etc/nftables.conf` è il file da cui si caricano all'avvio del server
- `nft add rule …` cambia solo quelle attive: al riavvio si perde

Per questo conviene modificare il file e poi ricaricarlo. Prima, `nft -c -f /etc/nftables.conf` lo
controlla senza applicarlo: un errore di scrittura in un firewall può chiuderti fuori.

## Non spegnerlo

"Togliamo il firewall e vediamo se va" è il `chmod 777` della rete: funziona, e apre tutto a tutti. Si
aggiunge la regola che manca, per la porta che serve, e basta.

```prova
nft list ruleset
cat /etc/nftables.conf
nft -c -f /etc/nftables.conf
systemctl status nftables --no-pager
ssh ufficio nc -zvw 2 gestionale 80
ssh ufficio nc -zvw 2 gestionale 8080
```
