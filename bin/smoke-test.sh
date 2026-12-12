#!/bin/bash
#
# Smoke test a running site: each edition's pages load, the API answers and
# filters, private files are not served, and no spell has been renumbered
# (saved spellbooks in visitors' browsers refer to spells by id).
#
#   bin/smoke-test.sh                       # production
#   APP_PATHS=/ bin/smoke-test.sh http://localhost:8000   # runserver, no prefix
#   bin/smoke-test.sh --fingerprint [URL]   # print each app's id fingerprint
#
# APP_PATHS lists where the editions' apps are served (default "/5e /5.5e"; "/"
# for an app at the root). Unless an app is at the root, it also checks that /
# and old search links (/?spell=...) go to the edition a visitor used last
# (5.5e the first time), and that old API and admin links go to the 5e app.
# Update the expected values below only when the data changes on purpose.

# Spell counts by source, then the sha256 of "<id>\t<name>" lines sorted by id.
expected_counts() {
  case $1 in
    5e) echo '{"total": 400, "phb": 363, "tce": 20, "xge": 17}' ;;
    5.5e) echo '{"total": 488, "tce": 12, "xge": 85, "xphb": 391}' ;;
  esac
}
expected_fingerprint() {
  case $1 in
    5e) echo d3ba18b650a3e4a4c297b095f2338ba7628da3cb5d9c442debc4c0b4f9c739f5 ;;
    5.5e) echo d38e60bb8a56ba9fd64260e975659e1401a42d1a4af2d75ec5f3e842e5100dad ;;
  esac
}

if [ "$1" = "--fingerprint" ]; then
  FINGERPRINT_ONLY=1
  shift
fi
BASE_URL=${1:-https://dndspells.devinhoward.ca}
BASE_URL=${BASE_URL%/}
APP_PATHS=${APP_PATHS-/5e /5.5e}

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
redirect() { curl -s -o /dev/null -w '%{http_code} %{redirect_url}' "$BASE_URL$1"; }
# A field of the settings the page passes to the frontend.
config() { # page, field
  python3 -c '
import json, re, sys
m = re.search(r"<script id=\"app-config\" type=\"application/json\">(.*?)</script>", sys.stdin.read())
print(json.loads(m.group(1)).get(sys.argv[1]) if m else "no config")' "$2" <<< "$1"
}

test_app() { # path the app is served under, without the trailing slash
  local app=$1
  local page spells summary fingerprint counts edition bundle
  page=$(curl -s "$BASE_URL$app/")
  edition=$(config "$page" edition)
  spells=$(curl -sf "$BASE_URL$app/api/spells.json") || {
    echo "FAIL  could not fetch $BASE_URL$app/api/spells.json"
    failures=$((failures + 1))
    return
  }
  summary=$(python3 -c '
import hashlib, json, sys
from collections import Counter
spells = json.load(sys.stdin)
lines = "\n".join("%d\t%s" % (s["id"], s["name"]) for s in sorted(spells, key=lambda s: s["id"]))
counts = Counter(s["source"] for s in spells)
print(hashlib.sha256(lines.encode()).hexdigest())
print(json.dumps({"total": len(spells), **dict(sorted(counts.items()))}))
' <<< "$spells")
  fingerprint=$(sed -n 1p <<< "$summary")
  counts=$(sed -n 2p <<< "$summary")

  if [ -n "$FINGERPRINT_ONLY" ]; then
    echo "$edition at $app/"
    echo "$fingerprint"
    echo "$counts"
    return
  fi

  echo "Smoke testing $BASE_URL$app/ ($edition)"
  [ "$edition" = 5e ] && OLD_LINKS_APP=$app
  check "home page" 200 "$(status "$app/")"
  check "shared search link" 200 "$(status "$app/?spell=Fireball")"
  check "admin login page" 200 "$(status "$app/admin/login/")"
  check "static CSS" 200 "$(status /static/global.css)"
  check "admin static CSS" 200 "$(status /static/admin/css/base.css)"
  # Only right if the web server tells Django the prefix it serves the app under.
  check "page's API path" "$app/api/" "$(config "$page" apiBase)"
  check "anonymous visitor not logged in" '{"authenticated": false}' "$(curl -s "$BASE_URL$app/api/whoami/")"
  check "page remembers the edition" "edition=$edition" \
    "$(curl -s -o /dev/null -D - "$BASE_URL$app/" | grep -io '^set-cookie: edition=[^;]*' | cut -d' ' -f2)"

  bundle=$(grep -o '/static/main-[0-9a-f]*\.js' <<< "$page" | head -1)
  check "page references a JS bundle" yes "$([ -n "$bundle" ] && echo yes || echo no)"
  [ -n "$bundle" ] && check "JS bundle $bundle" 200 "$(status "$bundle")"

  check "spell counts" "$(expected_counts "$edition")" "$counts"
  check "spell ids and names unchanged" "$(expected_fingerprint "$edition")" "$fingerprint"
  check "API filter ?source=xge" "$(python3 -c 'import json,sys; print(json.loads(sys.argv[1]).get("xge", 0))' "$counts")" \
    "$(curl -s "$BASE_URL$app/api/spells.json?source=xge" | python3 -c 'import json,sys; print(len(json.load(sys.stdin)))')"
  version=$(config "$page" dataVersion)
  headers=$(curl -s -o /dev/null -D - "$BASE_URL$app/api/spells.json?v=$version")
  if [ "$version" = None ]; then
    echo "      (spell list caching is off: DND_CACHE_SPELL_LIST)"
  else
    check "versioned spell list cached for a year" "public, max-age=31536000, immutable" \
      "$(grep -i '^cache-control:' <<< "$headers" | cut -d' ' -f2- | tr -d '\r')"
  fi
  check "spell list doesn't vary by cookie" "" "$(grep -i '^vary:' <<< "$headers" | grep -io cookie)"
  check "anonymous PATCH refused" 403 "$(curl -s -o /dev/null -w '%{http_code}' -X PATCH \
    -H 'Content-Type: application/json' -d '{"name":"Aid"}' "$BASE_URL$app/api/spells/1/")"
}

for path in $APP_PATHS; do
  test_app "${path%/}"
done
[ -n "$FINGERPRINT_ONLY" ] && exit 0

if [[ " $APP_PATHS " != *" / "* ]]; then
  echo "Home page and old links"
  home() { curl -s -o /dev/null -w '%{http_code} %{redirect_url}' -b "$1" "$BASE_URL/"; }
  check "/ goes to 5.5e the first time" "302 $BASE_URL/5.5e/" "$(home '')"
  check "/ goes back to 5e" "302 $BASE_URL/5e/" "$(home edition=5e)"
  check "/ goes back to 5.5e" "302 $BASE_URL/5.5e/" "$(home edition=5.5e)"
  check "/ ignores an unknown edition" "302 $BASE_URL/5.5e/" "$(home edition=junk)"
  old=$BASE_URL$OLD_LINKS_APP
  check "old search link goes to 5.5e the first time" "302 $BASE_URL/5.5e/?spell=Fireball" "$(redirect '/?spell=Fireball')"
  check "old search link goes back to 5e" "302 $BASE_URL/5e/?spell=Fireball" \
    "$(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' -b edition=5e "$BASE_URL/?spell=Fireball")"
  check "old API link goes to 5e" "302 $old/api/spells.json?source=xge" "$(redirect '/api/spells.json?source=xge')"
  check "old admin link goes to 5e" "302 $old/admin/" "$(redirect /admin/)"
fi

echo "Private files"
for path in /db.sqlite3 /db-5e.sqlite3 /db-5.5e.sqlite3 /.env /dndspells/localconfig.py /dndspells/settings.py /manage.py /.git/config /.git/HEAD; do
  check "private file $path not served" 404 "$(status "$path")"
done

if [ "$failures" -gt 0 ]; then
  echo "$failures check(s) failed"
  exit 1
fi
echo "All checks passed"
