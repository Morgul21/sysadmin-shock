mkdir "$(journalctl -u scansioni -o cat --no-pager | grep -o '/var/spool/scansioni-[a-z0-9]*' | tail -1)"
systemctl start scansioni
