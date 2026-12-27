sed -i 's/listen 127.0.0.1:80;/listen 80;/' /etc/nginx/sites-available/gestionale
systemctl restart nginx
