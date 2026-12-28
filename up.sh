#!/bin/bash
# Inside discourse/discourse_test:release: Postgres, Redis, a fresh production-mode Discourse, then seed.rb.
. /work/env.sh; set -e
redis-server /etc/redis/redis.conf --daemonize yes --logfile "" >/dev/null
mkdir -p /var/run/postgresql; chown -R postgres /var/run/postgresql
sudo -E -u postgres script/start_test_db.rb >/tmp/pg.log 2>&1
sudo -u postgres psql -qc "CREATE ROLE discourse LOGIN SUPERUSER PASSWORD 'discourse'"
createdb -h /var/run/postgresql discourse
bundle exec rake db:migrate >/tmp/migrate.log 2>&1 || { tail -20 /tmp/migrate.log; exit 1; }
cp /work/slow.rb config/initializers/999-slow.rb
bin/rails runner /work/seed.rb
