# Per i ticket della macchina con i servizi: il runner la mette dopo _lib.sh, di cui sostituisce `baseline`.
# UFFICIO è quello che _ufficio.sh ha stampato sul PC dell'ufficio, una riga "nome: valore" per prova.

ufficio() { printf '%s\n' "$UFFICIO" | sed -n "s/^$1: //p" | head -1; }

# Vale anche dopo un riavvio: un servizio fatto partire a mano ma non abilitato domani è di nuovo giù.
service_ok() {
    systemctl is-active -q "$1" || fail "il servizio $1 non è attivo"
    systemctl is-enabled -q "$1" 2>/dev/null || fail "il servizio $1 è attivo, ma al prossimo riavvio del server non riparte"
}

# La regola deve stare anche nel file: quelle aggiunte con `nft add rule` si perdono al riavvio.
saved_rule() {
    nft -c -f /etc/nftables.conf 2>/dev/null || fail "/etc/nftables.conf contiene un errore: al riavvio il firewall non si carica"
    sed 's/#.*//' /etc/nftables.conf | grep -Eq "$1" || fail "la regola vale adesso ma non è in /etc/nftables.conf: al riavvio si perde"
}

# Controlli comuni: il gestionale (originale) si apre dall'ufficio e nessuno ha "riparato" togliendo le protezioni.
baseline() {
    app_unchanged
    case "$(ufficio web)" in
        "Gestionale: ordini aperti:"*"(HTTP 200)") ;;
        *) fail "dal PC dell'ufficio il gestionale non funziona: $(ufficio web)" ;;
    esac
    for service in nginx gestionale-web nftables; do service_ok "$service"; done
    user=$(ps -o user= -p "$(systemctl show -p MainPID --value gestionale-web)")
    [ "$user" = app ] || fail "il gestionale web gira come $user invece che come app"
    [ "$(ufficio 'porta non usata')" != 7 ] || nft list ruleset | grep -q reject \
        || fail "il firewall lascia entrare tutto (correzione eccessiva)"
    no_world_writable /srv /etc /opt
}
