"""
Settings for the test suite: `python manage.py test --settings=dndspells.settings_test`.

Deployment secrets live in dndspells/localconfig.py, which tests don't use,
so tests get their own throwaway key. The webpack stats file
points at a fixture so tests don't need a JS build.
"""
from .settings import *  # noqa: F401,F403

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
