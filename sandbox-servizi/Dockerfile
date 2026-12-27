# La macchina "servizi": un server Debian con systemd, servizi di rete e firewall.
# La usano le lezioni e i ticket con `machine = "servizi"`; gli altri restano su sandbox/.
# Dalla stessa immagine nasce anche il PC dell'ufficio (ufficio.sh), da cui si prova il gestionale.
FROM debian:bookworm-slim

# policy-rc.d: durante il build non c'è systemd, i servizi non vanno avviati.
RUN printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d && chmod +x /usr/sbin/policy-rc.d \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
        systemd systemd-sysv procps psmisc acl less nano python3 \
        nginx-light openssh-server openssh-client cron nftables \
        iproute2 iputils-ping netbase netcat-openbsd curl \
    && rm -rf /var/lib/apt/lists/* /usr/sbin/policy-rc.d \
    && useradd --create-home --shell /bin/bash app \
    && useradd --create-home --shell /bin/bash giulia

# Il gestionale web: nginx (porta 80) -> server.py (8080, utente app) -> archivio (9000, sul PC dell'ufficio).
COPY app/server.py /srv/gestionale/server.py
COPY app/archivio.py /srv/archivio/archivio.py
COPY etc/web.conf /etc/gestionale/web.conf
COPY etc/gestionale-web.service /etc/systemd/system/gestionale-web.service
COPY etc/nginx-gestionale /etc/nginx/sites-available/gestionale
COPY etc/nftables.conf /etc/nftables.conf
COPY etc/hosts /usr/local/share/sandbox/hosts
COPY etc/ssh_config /root/.ssh/config
COPY avvio.sh ufficio.sh /usr/local/sbin/

# La chiave con cui il server entra sul PC dell'ufficio: vale solo tra le due macchine di prova.
RUN chmod 755 /usr/local/sbin/avvio.sh /usr/local/sbin/ufficio.sh \
    && chmod 644 /srv/gestionale/server.py /srv/archivio/archivio.py /etc/nginx/sites-available/gestionale \
        /etc/systemd/system/gestionale-web.service /etc/gestionale/web.conf \
    && chmod 755 /etc/nftables.conf \
    && rm /etc/nginx/sites-enabled/default \
    && ln -s /etc/nginx/sites-available/gestionale /etc/nginx/sites-enabled/gestionale \
    && chmod 700 /root/.ssh && chmod 600 /root/.ssh/config \
    && ssh-keygen -q -t ed25519 -N "" -C sandbox -f /root/.ssh/id_ed25519 \
    && install -d -m 700 -o giulia -g giulia /home/giulia/.ssh \
    && install -m 600 -o giulia -g giulia /root/.ssh/id_ed25519.pub /home/giulia/.ssh/authorized_keys \
    && systemctl enable gestionale-web nginx ssh cron nftables \
    && systemctl mask systemd-logind getty@tty1 console-getty systemd-udevd systemd-timesyncd \
        apt-daily.timer apt-daily-upgrade.timer e2scrub_all.timer fstrim.timer dpkg-db-backup.timer \
    && echo "PROMPT_COMMAND='history -a'" >> /root/.bashrc

CMD ["/usr/local/sbin/avvio.sh"]
