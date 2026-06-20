#!/bin/sh
set -e
# init the db on first boot only
if [ ! -f /app/instance/eventmaster.sqlite ]; then
  echo "first run: setting up database..."
  flask --app app init-db
fi
exec gunicorn --bind 0.0.0.0:5000 --workers 3 "app:create_app()"
