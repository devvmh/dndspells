"""
The site serves each D&D edition as its own app under its own URL prefix
(/5e/, /5.5e/), from one checkout. DND_EDITION picks the edition; each has
its own database.
"""
import os

from django.core.exceptions import ImproperlyConfigured

# path: where the web server serves the edition's app.
# sources: the order the source picker lists them in; others follow by name.
EDITIONS = {
  '5e': {'label': '5e (2014)', 'path': '/5e/', 'cookie_suffix': '5e',
         'default_sources': ['phb'], 'sources': ['phb', 'xge', 'tce']},
  '5.5e': {'label': '5.5e (2024)', 'path': '/5.5e/', 'cookie_suffix': '55e',
           'default_sources': ['xphb'], 'sources': ['xphb', 'xge', 'tce']},
}


def _slugs(value, name):
  slugs = [s.strip() for s in value.split(',') if s.strip()]
  unknown = [s for s in slugs if s not in EDITIONS]
  if unknown:
    raise ImproperlyConfigured(
      f"{name}: unknown edition {', '.join(unknown)}; expected one of {', '.join(EDITIONS)}")
  return slugs


def current_edition(environ):
  """DND_EDITION, default 5e."""
  slugs = _slugs(environ.get('DND_EDITION', '5e'), 'DND_EDITION')
  if len(slugs) != 1:
    raise ImproperlyConfigured('DND_EDITION: give exactly one edition')
  return slugs[0]


def active_editions(environ):
  """DND_ACTIVE_EDITIONS: the editions the switcher offers, default 5e."""
  return _slugs(environ.get('DND_ACTIVE_EDITIONS', '5e'), 'DND_ACTIVE_EDITIONS')


def database_path(base_dir, edition):
  path = os.path.join(base_dir, f'db-{edition}.sqlite3')
  # Before editions, the 5e database was db.sqlite3. Using the new name
  # before it's renamed would silently start an empty database.
  old = os.path.join(base_dir, 'db.sqlite3')
  if edition == '5e' and os.path.exists(old) and not os.path.exists(path):
    raise ImproperlyConfigured(f'Rename {old} to {path}')
  return path
