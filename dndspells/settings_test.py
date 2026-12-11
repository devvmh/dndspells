"""
Settings for the test suite: `python manage.py test --settings=dndspells.settings_test`.

Deployment secrets come from the environment or dndspells/localconfig.py,
which tests don't need, so tests get their own throwaway key. The webpack
stats file points at a fixture so tests don't need a JS build.
"""
import os

# settings.py refuses to load without a key when DEBUG is off.
os.environ.setdefault('DJANGO_SECRET_KEY', 'test-only-not-secret')

from .settings import *  # noqa: E402,F401,F403

SECRET_KEY = 'test-only-not-secret'
DEBUG = False
ALLOWED_HOSTS = ['testserver']

PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']  # fast, tests only

WEBPACK_LOADER = {
  'DEFAULT': {
    'BUNDLE_DIR_NAME': './',
    'STATS_FILE': os.path.join(BASE_DIR, 'spells/tests/fixtures/webpack-stats.json'),
    'CACHE': False,
  }
}
