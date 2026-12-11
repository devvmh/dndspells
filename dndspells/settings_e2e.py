"""
Settings for the end-to-end (Playwright) tests: a JS bundle built by
`npm run build:e2e` (separate from the deployed one), served by
`runserver --insecure`, with a throwaway database of fixture spells.
bin/e2e-server.sh creates the database and starts the server.
"""
import os

# settings.py may refuse to load without a key when DEBUG is off.
os.environ.setdefault('DJANGO_SECRET_KEY', 'e2e-only-not-secret')

from .settings import *  # noqa: E402,F401,F403

SECRET_KEY = 'e2e-only-not-secret'
DEBUG = False
ALLOWED_HOSTS = ['127.0.0.1', 'localhost']
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = False  # served over plain HTTP

DATABASES = {
  'default': {
    'ENGINE': 'django.db.backends.sqlite3',
    'NAME': os.path.join(BASE_DIR, 'js', 'e2e-results', 'db.sqlite3'),
  }
}

PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']  # fast, tests only

E2E_DIR = os.path.join(BASE_DIR, 'js', 'e2e-results')
STATICFILES_DIRS = (
  os.path.join(BASE_DIR, 'css'),
  os.path.join(E2E_DIR, 'lib'),
)
WEBPACK_LOADER = {
  'DEFAULT': {
    'BUNDLE_DIR_NAME': './',
    'STATS_FILE': os.path.join(E2E_DIR, 'webpack-stats.json'),
  }
}
