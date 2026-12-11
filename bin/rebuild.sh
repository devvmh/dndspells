#!/bin/bash
#
# Deploy the latest master: update the code and dependencies, migrate, build
# the JS bundle, collect static files and restart the app.
#
#   bin/rebuild.sh
#
# Back up the databases first if this deploy has migrations.
#
# Static files keep the new bundle and the one it replaced. To roll back the
# frontend, restore the previous stats file and restart:
#
#   cp js/webpack-stats.previous.json js/webpack-stats.json
#   passenger-config restart-app "$PWD"

set -e
cd "$(dirname "$0")/.."

# The bundle the site serves now, if any.
bundle_in() { grep -o '"main-[0-9a-f]*\.js"' "$1" 2>/dev/null | head -1 | tr -d '"'; }
previous=$(bundle_in js/webpack-stats.json)
if [ -n "$previous" ]; then
  cp -p js/webpack-stats.json js/webpack-stats.previous.json
fi

git pull --ff-only

venv313/bin/pip install -r requirements.txt
# Every edition's database: 5e always, the others once they've been created.
for edition in $(venv313/bin/python -c 'from dndspells.editions import EDITIONS; print(*EDITIONS)'); do
  if [ "$edition" = 5e ] || [ -e "db-$edition.sqlite3" ]; then
    DND_EDITION=$edition venv313/bin/python manage.py migrate
  fi
done

# shellcheck disable=SC1090
source ~/.nvm/nvm.sh
nvm use 24
(cd js && rm -rf lib && npm ci && npm run build)
current=$(bundle_in js/webpack-stats.json)

venv313/bin/python manage.py collectstatic --noinput

# Remove older bundles, keeping the new one and the one it replaced.
for f in static/main-*.js static/main-*.js.LICENSE.txt; do
  [ -e "$f" ] || continue
  name=$(basename "$f")
  case "$name" in
    "$current"|"$current.LICENSE.txt"|"$previous"|"$previous.LICENSE.txt") ;;
    *) rm -f "$f" ;;
  esac
done

echo "Fixing perms..."
bin/fix-permissions.sh

passenger-config restart-app "$PWD"
echo "Deployed $current (previous: ${previous:-none})"
