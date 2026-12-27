sed -i 's/server_name gestionale www.gestionale$/server_name gestionale www.gestionale;/' /etc/nginx/sites-available/gestionale
systemctl start nginx
