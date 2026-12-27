sed -i '/dport 8631/d' /etc/nftables.conf
systemctl reload nftables
