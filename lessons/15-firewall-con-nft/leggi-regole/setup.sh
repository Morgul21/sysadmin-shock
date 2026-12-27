port=$(pick 5432 8443 9100)
sed -i "/dport 80 accept/a \        tcp dport $port accept" /etc/nftables.conf
systemctl reload nftables
save porta "$port"
