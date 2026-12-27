set -- $(shuf -i 8200-8900 -n 3)
web_unit catalogo 127.0.0.1 "$1"
web_unit inventario 127.0.0.1 "$2"
web_unit stampe 127.0.0.1 "$3"
