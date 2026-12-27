Un **servizio** è un programma che gira in sottofondo, senza nessuno davanti: il sito web, il database, il
firewall. Su quasi tutti i Linux di oggi li gestisce **systemd**, il primo processo che parte e quello che
avvia tutti gli altri. Il comando per parlarci è `systemctl`.

Da questa lezione in poi il server di prova è un altro: ha i servizi veri, una rete e un firewall.

## Guardare lo stato

`systemctl status nginx` mostra tutto di un servizio. Le righe che contano:

- `Loaded`: il file che lo descrive, e se parte da solo all'avvio del server (`enabled`) o no (`disabled`)
- `Active`: se gira adesso (`active (running)`), è fermo (`inactive`) o ha provato a partire senza
  riuscirci (`failed`)
- `Main PID`: il suo processo
- in fondo, gli ultimi messaggi che ha scritto

Per uno sguardo d'insieme:

- `systemctl --failed`: solo i servizi che non sono riusciti a partire
- `systemctl list-units --type=service`: tutti quelli caricati

## Adesso e al prossimo avvio

Sono due cose diverse, ed è l'errore più comune:

- **adesso**: `start` avvia, `stop` ferma, `restart` ferma e riavvia
- **al prossimo avvio del server**: `enable` lo fa partire da solo, `disable` no

Un servizio avviato con `start` ma non abilitato va benissimo, fino al primo riavvio. Con `enable --now`
fai le due cose insieme.

## Dopo aver cambiato una configurazione

Un servizio legge la sua configurazione quando parte: se cambi il file, non se ne accorge. Con `restart`
riparte da capo; alcuni, come nginx, sanno anche rileggerla senza fermarsi, con `reload`.

```prova
systemctl status nginx --no-pager
systemctl --failed
systemctl list-units --type=service --no-pager
systemctl is-enabled nginx
systemctl cat gestionale-web --no-pager
```
