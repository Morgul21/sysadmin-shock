web_unit stampe 0.0.0.0 8631
sed -i '/dport 80 accept/a \        tcp dport 8631 accept comment "stampe"' /etc/nftables.conf
systemctl reload nftables
