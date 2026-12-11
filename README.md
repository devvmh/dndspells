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

Each edition has its own database, `db-<edition>.sqlite3` (`db-5e.sqlite3`,
`db-5.5e.sqlite3`). Create one with
`DND_EDITION=5.5e venv313/bin/python manage.py migrate`. An existing
`db.sqlite3` from before editions is the 5e database: rename it to
`db-5e.sqlite3`. The site won't start until you do.

Keep `.env` readable only by the app's user (`bin/fix-permissions.sh` does
this).

### Run on a passenger web server

Install Phusion Passenger + nginx and serve `dndspells/passenger_wsgi.py`.
Point nginx's `root` at the empty `public/` directory, never at the project
directory, so only `static/` is served as files.

Each edition runs as its own Passenger app under its own URL prefix, from the
same checkout. Passenger tells Django the prefix (`passenger_base_uri`), so
the URLs Django builds include it. For example, with 5e at `/5e/`:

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

      # The default edition, and links from before there were editions
      # (/?spell=..., /api/..., /admin/...). 302s, so they can change later.
      location = / { return 302 /5e/$is_args$args; }
      location ~ ^/(api|api-auth|admin)/ { return 302 /5e$request_uri; }
    }

Another edition gets its own `location` block with its own prefix,
`passenger_app_group_name` and `DND_EDITION`, for example `/5.5e`,
`dndspells-55e` and `5.5e`. `bin/rebuild.sh` restarts every edition's app.

You also need to run `python manage.py collectstatic`. You can just run
`bin/rebuild.sh` if you aren't sure.
