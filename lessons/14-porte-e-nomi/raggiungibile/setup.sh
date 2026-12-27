set -- $(shuf -i 8200-8900 -n 2)
local=$(pick catalogo inventario)
for name in catalogo inventario; do
    [ "$name" = "$local" ] && address=127.0.0.1 || address=0.0.0.0
    web_unit "$name" "$address" "$1"
    shift
done
save locale "$local"
