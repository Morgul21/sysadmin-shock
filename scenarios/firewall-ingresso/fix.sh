sed -i '/dport 22 accept/a tcp dport 80 accept' /etc/nftables.conf
systemctl reload nftables
