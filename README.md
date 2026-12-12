Django/React project to host DND 5e spell data

To install dependencies / set up environment (Python 3.13, Node 24):

    python3.13 -m venv venv313
    venv313/bin/pip install -r requirements.txt
    (cd js && npm ci)

### Run locally

Terminal 1:

    cd js
    npm run build:watch

Terminal 2:

    DJANGO_DEBUG=1 venv313/bin/python manage.py runserver

### Tests

    bin/test.sh          # Django and Jest
    bin/test.sh --e2e    # also the Playwright browser tests
    (cd js && npm run e2e:report)   # videos and traces of the browser tests

### Configuration

Deployment settings are environment variables. Put them in a `.env` file in
the project root (not in git): copy `.env.example` and fill it in. Variables
already set in the environment take precedence over the file.

| Variable | Default |
|---|---|
| `DJANGO_SECRET_KEY` | none: required unless `DJANGO_DEBUG` is on |
| `DJANGO_DEBUG` (`1`/`true`/`yes`) | off |
| `DJANGO_ALLOWED_HOSTS` (comma-separated) | none |
| `DND_EDITION` (`5e` or `5.5e`): the edition this app serves | `5e` |
| `DND_ACTIVE_EDITIONS` (comma-separated): the editions the switcher offers | `5e` |
| `DND_CACHE_SPELL_LIST` (`0`/`false`/`no` to turn off): browsers keep the spell list until the spells change | on |

Each edition has its own database, `db-<edition>.sqlite3` (`db-5e.sqlite3`,
`db-5.5e.sqlite3`). Create one with
`DND_EDITION=5.5e venv313/bin/python manage.py migrate`. An existing
`db.sqlite3` from before editions is the 5e database: rename it to
`db-5e.sqlite3`. The site won't start until you do.

The 5.5e spells come from [5etools](https://github.com/5etools-mirror-3/5etools-src)'
data files. Download `data/spells/spells-xphb.json`, `spells-xge.json`,
`spells-tce.json` and `data/generated/gendata-spell-source-lookup.json` into
an empty directory, then:

    DND_EDITION=5.5e venv313/bin/python manage.py import_5etools \
      spells-xphb.json spells-xge.json spells-tce.json \
      --class-lookup gendata-spell-source-lookup.json \
      --books XPHB,XGE,TCE,EFA \
      --classes Artificer,Bard,Cleric,Druid,Paladin,Ranger,Sorcerer,Warlock,Wizard

`--books` takes class lists from the 2024 Player's Handbook and the 2024
Artificer (EFA), plus Xanathar's and Tasha's for their own spells; spells
those books reprinted in the 2024 Player's Handbook are skipped. Re-running it
updates spells in place and keeps their ids. Add `--dry-run` to see what
would change first.

Keep `.env` readable only by the app's user (`bin/fix-permissions.sh` does
this).

### Run on a passenger web server

Install Phusion Passenger + nginx and serve `dndspells/passenger_wsgi.py`.
Point nginx's `root` at the empty `public/` directory, never at the project
directory, so only `static/` is served as files.

Each edition runs as its own Passenger app under its own URL prefix, from the
same checkout. Passenger tells Django the prefix (`passenger_base_uri`), so
the URLs Django builds include it. For example, with 5e at `/5e/` and 5.5e
at `/5.5e/`:

    # / sends a visitor to the edition they used last (the page sets the
    # edition cookie), or to 5.5e the first time.
    map $cookie_edition $edition_home {
      5e /5e/;
      5.5e /5.5e/;
      default /5.5e/;
    }

    server {
      listen 80;
      server_name dndspells.example.com;
      root /home/dndspells/dndspells/public;

      location /static/ {
        alias /home/dndspells/dndspells/static/;
        expires max;
      }

      location ~ ^/5e(/.*|$) {
        passenger_enabled on;
        passenger_app_type wsgi;
        passenger_base_uri /5e;
        passenger_app_root /home/dndspells/dndspells/dndspells;
        passenger_app_group_name dndspells-5e;
        passenger_env_var DND_EDITION 5e;
        passenger_python /home/dndspells/dndspells/venv313/bin/python;
        passenger_friendly_error_pages off;
      }

      location ~ ^/5\.5e(/.*|$) {
        passenger_enabled on;
        passenger_app_type wsgi;
        passenger_base_uri /5.5e;
        passenger_app_root /home/dndspells/dndspells/dndspells;
        passenger_app_group_name dndspells-55e;
        passenger_env_var DND_EDITION 5.5e;
        passenger_python /home/dndspells/dndspells/venv313/bin/python;
        passenger_friendly_error_pages off;
      }

      # Old search links (/?spell=...) go there too, since they don't say
      # which edition they meant. Bookmarks of /api/... and /admin/... are
      # to 5e. 302s, so they can change later.
      location = / { return 302 $edition_home$is_args$args; }
      location ~ ^/(api|api-auth|admin)/ { return 302 /5e$request_uri; }
    }

Each edition's block needs its own prefix, `passenger_app_group_name` and
`DND_EDITION`. Set `DND_ACTIVE_EDITIONS=5e,5.5e` in `.env` so both apps offer
the switcher. `bin/rebuild.sh` restarts every edition's app, and
`bin/smoke-test.sh` tests both.

You also need to run `python manage.py collectstatic`. You can just run
`bin/rebuild.sh` if you aren't sure.
