# nginx ascolta solo su 127.0.0.1: dal server va, dagli altri computer no.
sed -i 's/listen 80;/listen 127.0.0.1:80;/' /etc/nginx/sites-available/gestionale
systemctl restart nginx
