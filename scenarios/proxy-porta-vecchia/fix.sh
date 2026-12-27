sed -i 's/127.0.0.1:8080/127.0.0.1:8081/' /etc/nginx/sites-available/gestionale
systemctl reload nginx
