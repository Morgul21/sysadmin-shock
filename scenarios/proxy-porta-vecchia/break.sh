# Il gestionale è passato alla porta 8081, ma nginx continua a cercarlo sulla 8080.
sed -i 's/^PORT=8080$/PORT=8081/' /etc/gestionale/web.conf
systemctl restart gestionale-web
