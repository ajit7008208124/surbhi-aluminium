#!/usr/bin/env bash
set -eu

# Oryx installs dependencies and collects static files during deployment.
# Migrations are disabled by default and must only be enabled for one controlled startup.
case "${DB_SQLITE_PATH:-}" in
  /home/data/*)
    mkdir -p /home/data
    ;;
esac

if [ "${RUN_DB_MIGRATIONS:-0}" = "1" ]; then
  echo "Running requested database migrations. Disable RUN_DB_MIGRATIONS after success."
  python manage.py migrate --noinput
fi

if [ "${BOOTSTRAP_ADMIN:-0}" = "1" ]; then
  echo "Running requested initial administrator setup."
  python manage.py bootstrap_admin
fi

exec gunicorn \
  --bind 0.0.0.0:8000 \
  --timeout 600 \
  --access-logfile - \
  --error-logfile - \
  wsgi:application