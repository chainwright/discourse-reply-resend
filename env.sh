export RAILS_ENV=production LOAD_PLUGINS=0 DISCOURSE_HOSTNAME=localhost DISCOURSE_DB_NAME=discourse DISCOURSE_DB_USERNAME=discourse DISCOURSE_DB_PASSWORD=discourse DISCOURSE_DB_HOST=/var/run/postgresql DISCOURSE_DB_SOCKET=/var/run/postgresql DISCOURSE_SMTP_ADDRESS=localhost DISCOURSE_SERVE_STATIC_ASSETS=true UNICORN_WORKERS=4 UNICORN_SIDEKIQS=0 PGUSER=discourse PGPASSWORD=discourse
git config --global --add safe.directory /var/www/discourse
cd /var/www/discourse
