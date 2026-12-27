# Il giro di vite sul firewall: tra i collegamenti in uscita permessi non c'è più quello all'archivio.
sed -i '/dport 9000 accept/d' /etc/nftables.conf
systemctl reload nftables
