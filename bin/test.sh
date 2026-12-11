#!/bin/bash
#
# Run both test suites: Django (API, views, migrations) and Jest (React app).
# Neither touches the production database or the built JS bundle.
#
#   bin/test.sh
#
# Jest runs on Node 24 via nvm, whatever the default Node is.

set -e
cd "$(dirname "$0")/.."

echo "== Django =="
venv313/bin/python manage.py test --settings=dndspells.settings_test

echo
echo "== Jest =="
# shellcheck disable=SC1090
source ~/.nvm/nvm.sh
cd js
nvm use 24 >/dev/null
BROWSERSLIST_IGNORE_OLD_DATA=1 npx jest
