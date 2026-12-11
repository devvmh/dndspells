#!/bin/bash
#
# Run the test suites: Django (API, views, migrations), Jest (React app) and
# ESLint.
# Neither touches the production database or the built JS bundle.
#
#   bin/test.sh
#   bin/test.sh --e2e   # also build the bundle and run the Playwright tests
#
# Jest and Playwright run on Node 24 via nvm, whatever the default Node is.
# Playwright's report (videos, traces): cd js && npm run e2e:report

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

echo
echo "== ESLint =="
npm run lint --silent && echo "No problems"

if [ "$1" = "--e2e" ]; then
  echo
  echo "== End-to-end (Playwright) =="
  npm run build:e2e --silent
  npm run e2e
fi
