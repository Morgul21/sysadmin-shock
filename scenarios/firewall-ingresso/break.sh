# Nel riordino delle regole è sparita quella del gestionale: la porta 80 finisce nel "tutto il resto, no".
sed -i '/dport 80 accept/d' /etc/nftables.conf
systemctl reload nftables
