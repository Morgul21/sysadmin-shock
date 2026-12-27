#!/bin/sh
# Il PC dell'ufficio: ci si entra con ssh per provare il gestionale da fuori, e tiene l'archivio degli ordini.
# Niente systemd e nessun privilegio: non è la macchina da riparare.
set -e
mkdir -p /run/sshd
/usr/sbin/sshd
exec runuser -u app -- python3 /srv/archivio/archivio.py
