dir="/var/spool/scansioni-$(word)"
cat > /opt/scansioni.sh <<EOF
[ -d $dir ] || { echo "ERRORE: la cartella $dir non esiste"; exit 1; }
echo "in attesa di scansioni in $dir"
exec sleep infinity
EOF
unit scansioni "/bin/sh /opt/scansioni.sh"
systemctl start scansioni
wait_failed scansioni
save cartella "$dir"
save hash "$(sha256sum /opt/scansioni.sh)"
