sed -i '/ssh verso gli altri PC/a tcp dport 9000 accept' /etc/nftables.conf
systemctl reload nftables
