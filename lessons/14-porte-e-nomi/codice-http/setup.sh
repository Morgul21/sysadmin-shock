code=$(pick 403 404 500 503)
sed -i "s|^    location / {|    location /magazzino {\n        return $code;\n    }\n\n&|" /etc/nginx/sites-available/gestionale
systemctl reload nginx
for _ in $(seq 50); do
    [ "$(curl -s -o /dev/null -w '%{http_code}' http://localhost/magazzino)" = "$code" ] && exit 0
    sleep 0.1
done
echo "nginx non ha riletto la configurazione" >&2
exit 1
