#!/bin/sh
# Prepara la base (migraciones con candado, caché y datos demo) y arranca la app.
set -e
python manage.py preparar_bd --demo
exec "$@"
