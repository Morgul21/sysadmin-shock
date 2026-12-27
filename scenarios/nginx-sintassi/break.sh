# Una modifica a mano al sito: si è perso il punto e virgola, e nginx non riparte più.
sed -i 's/server_name gestionale;/server_name gestionale www.gestionale/' /etc/nginx/sites-available/gestionale
systemctl restart nginx || true
! systemctl is-active -q nginx
