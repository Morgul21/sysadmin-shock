errors=$(rnd 4 15)
cat > /opt/spedizioni.sh <<EOF
for i in \$(seq 40); do
    echo "spedizione \$i registrata"
    [ \$i -gt $errors ] || echo "ERRORE spedizione \$i: corriere non disponibile"
done
echo "fine del giro"
exec sleep infinity
EOF
unit spedizioni "/bin/sh /opt/spedizioni.sh"
systemctl start spedizioni
for _ in $(seq 50); do
    journalctl --sync
    journalctl -u spedizioni -o cat --no-pager | grep -q 'fine del giro' && exit 0
    sleep 0.1
done
echo "spedizioni non ha scritto i suoi messaggi" >&2
exit 1
