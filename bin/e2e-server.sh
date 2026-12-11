#!/bin/bash
#
# Start a server for the end-to-end tests on 127.0.0.1:8765: a fresh database
# of fixture spells, an "admin" superuser, and the e2e JS bundle (run
# `npm run build:e2e` in js/ first). Playwright starts this itself; see
# js/playwright.config.js.
#
#   bin/e2e-server.sh

set -e
cd "$(dirname "$0")/.."

PYTHON=${PYTHON:-venv313/bin/python}
export DJANGO_SETTINGS_MODULE=dndspells.settings_e2e

mkdir -p js/e2e-results
rm -f js/e2e-results/db.sqlite3
"$PYTHON" manage.py migrate --verbosity 0
"$PYTHON" manage.py load_test_data --admin-password "${E2E_ADMIN_PASSWORD:-e2e-password}"
exec "$PYTHON" manage.py runserver --insecure --noreload 127.0.0.1:8765
