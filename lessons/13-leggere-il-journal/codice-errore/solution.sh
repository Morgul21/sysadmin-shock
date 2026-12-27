journalctl -u fatture -o cat --no-pager | grep -o 'ERRORE E-[0-9]*' | tail -1 | cut -d' ' -f2
