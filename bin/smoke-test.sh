#!/bin/bash
#
# Smoke test a running site: pages load, the API answers and filters, private
# files are not served, and no spell has been renumbered (saved spellbooks in
# visitors' browsers refer to spells by id).
#
#   bin/smoke-test.sh                       # production
#   bin/smoke-test.sh http://localhost:8000
#   bin/smoke-test.sh --fingerprint [URL]   # print the current id fingerprint
#
# Update EXPECTED_* below only when the data changes on purpose.

EXPECTED_COUNTS='{"total": 400, "phb": 363, "xge": 17, "tce": 20}'
# sha256 of "<id>\t<name>" lines, sorted by id
EXPECTED_FINGERPRINT=43d3ad0d8c8bd3c0004d9ffc227387839026861585dec59bb962d19455fba6f3

if [ "$1" = "--fingerprint" ]; then
  FINGERPRINT_ONLY=1
  shift
fi
BASE_URL=${1:-https://dndspells.devinhoward.ca}
BASE_URL=${BASE_URL%/}

failures=0
check() { # description, expected, actual
  if [ "$2" = "$3" ]; then
    echo "ok    $1"
  else
    echo "FAIL  $1: expected $2, got $3"
    failures=$((failures + 1))
  fi
}
status() { curl -s -o /dev/null -w '%{http_code}' "$BASE_URL$1"; }

spells=$(curl -sf "$BASE_URL/api/spells.json") || { echo "FAIL  could not fetch $BASE_URL/api/spells.json"; exit 1; }

summary=$(python3 -c '
import hashlib, json, sys
from collections import Counter
spells = json.load(sys.stdin)
lines = "\n".join("%d\t%s" % (s["id"], s["name"]) for s in sorted(spells, key=lambda s: s["id"]))
counts = Counter(s["source"] for s in spells)
print(hashlib.sha256(lines.encode()).hexdigest())
print(json.dumps({"total": len(spells), "phb": counts["phb"], "xge": counts["xge"], "tce": counts["tce"]}))
' <<< "$spells")
fingerprint=$(sed -n 1p <<< "$summary")
counts=$(sed -n 2p <<< "$summary")

if [ -n "$FINGERPRINT_ONLY" ]; then
  echo "$fingerprint"
  echo "$counts"
  exit 0
fi

echo "Smoke testing $BASE_URL"
check "home page" 200 "$(status /)"
check "shared search link" 200 "$(status '/?spell=Fireball')"
check "admin login page" 200 "$(status /admin/login/)"
check "static CSS" 200 "$(status /static/global.css)"
check "admin static CSS" 200 "$(status /static/admin/css/base.css)"

bundle=$(curl -s "$BASE_URL/" | grep -o '/static/main-[0-9a-f]*\.js' | head -1)
check "page references a JS bundle" yes "$([ -n "$bundle" ] && echo yes || echo no)"
[ -n "$bundle" ] && check "JS bundle $bundle" 200 "$(status "$bundle")"

check "spell counts" "$EXPECTED_COUNTS" "$counts"
check "spell ids and names unchanged" "$EXPECTED_FINGERPRINT" "$fingerprint"
xge=$(curl -s "$BASE_URL/api/spells.json?source=xge" | python3 -c 'import json,sys; print(len(json.load(sys.stdin)))')
check "API filter ?source=xge" 17 "$xge"
check "anonymous PATCH refused" 403 "$(curl -s -o /dev/null -w '%{http_code}' -X PATCH \
  -H 'Content-Type: application/json' -d '{"name":"Aid"}' "$BASE_URL/api/spells/1/")"

for path in /db.sqlite3 /db-5e.sqlite3 /db-5.5e.sqlite3 /.env /dndspells/localconfig.py /dndspells/settings.py /manage.py /.git/config /.git/HEAD; do
  check "private file $path not served" 404 "$(status "$path")"
done

if [ "$failures" -gt 0 ]; then
  echo "$failures check(s) failed"
  exit 1
fi
echo "All checks passed"
