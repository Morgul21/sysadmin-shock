Quando un servizio non parte, `systemctl` dice **che** è fallito; il **perché** è nei suoi messaggi.
systemd li raccoglie tutti nel **journal**, un registro unico per tutto il server.

## journalctl: leggere il registro

- `journalctl -u nginx`: solo i messaggi di un servizio. È quello che userai di più
- `journalctl -n 20`: solo gli ultimi 20
- `journalctl -f`: resta aperto e mostra quelli nuovi mentre arrivano (si esce con Ctrl+C)
- `journalctl -b`: solo dall'ultimo avvio del server
- `journalctl -p err`: solo gli errori

Le opzioni si sommano: `journalctl -u nginx -n 20`. Se l'output è lungo si apre in `less`: frecce per
muoversi, `G` per andare in fondo, `q` per uscire. Con `--no-pager` lo stampa tutto insieme.

## Leggere un avvio fallito

Di solito ci sono tre righe, in quest'ordine:

- `Started …`: systemd ha lanciato il programma
- uno o più messaggi del programma: **qui c'è il motivo**
- `Main process exited, code=exited, status=1/FAILURE`: il programma è uscito con un errore

Non fermarti all'ultima riga, che è uguale per tutti i guasti: risali a quella scritta dal programma.

## Alcuni servizi scrivono anche altrove

nginx, per esempio, tiene i suoi errori in `/var/log/nginx/error.log`. E prima di riavviarlo si può
controllare la configurazione con `nginx -t`, che dice file e riga dell'errore.

```prova
journalctl -u gestionale-web --no-pager
journalctl -n 10 --no-pager
journalctl -p err --no-pager
journalctl -u ssh -n 5 --no-pager
nginx -t
```
