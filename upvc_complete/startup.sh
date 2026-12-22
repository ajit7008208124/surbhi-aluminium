#!/usr/bin/env bash
set -eu

# Oryx installs dependencies and collects static files during deployment.
# Database migrations are performed separately, once per release.
case "${DB_SQLITE_PATH:-}" in
  /home/data/*)
    mkdir -p /home/data
    ;;
esac

exec gunicorn \
  --bind 0.0.0.0:8000 \
  --timeout 600 \
  --access-logfile - \
  --error-logfile - \
  wsgi:application