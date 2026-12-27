ss -Htlnp | grep "pid=$(systemctl show -p MainPID --value stampe)," | awk '{print $4}' | cut -d: -f2
