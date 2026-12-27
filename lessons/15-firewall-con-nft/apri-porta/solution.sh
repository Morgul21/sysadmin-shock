sed -i '/dport 80 accept/a tcp dport 8631 accept' /etc/nftables.conf
systemctl reload nftables
