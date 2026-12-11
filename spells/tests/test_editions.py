"""Choosing the edition and its database (dndspells/editions.py)."""
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from dndspells import editions


class EditionTests(SimpleTestCase):
  def test_default_edition(self):
    self.assertEqual(editions.current_edition({}), '5e')
    self.assertEqual(editions.active_editions({}), ['5e'])

  def test_chosen_edition(self):
    self.assertEqual(editions.current_edition({'DND_EDITION': '5.5e'}), '5.5e')
    self.assertEqual(editions.active_editions({'DND_ACTIVE_EDITIONS': '5e, 5.5e'}), ['5e', '5.5e'])

  def test_unknown_edition(self):
    with self.assertRaisesMessage(ImproperlyConfigured, 'unknown edition 6e'):
      editions.current_edition({'DND_EDITION': '6e'})
    with self.assertRaisesMessage(ImproperlyConfigured, 'unknown edition 4e'):
      editions.active_editions({'DND_ACTIVE_EDITIONS': '5e,4e'})

  def test_exactly_one_edition(self):
    for value in ['', '5e,5.5e']:
      with self.assertRaisesMessage(ImproperlyConfigured, 'exactly one'):
        editions.current_edition({'DND_EDITION': value})

  def test_settings(self):
    self.assertEqual(settings.EDITION, '5e')
    self.assertEqual(settings.EDITION_LABEL, '5e (2014)')
    self.assertEqual(settings.DEFAULT_SOURCES, ['phb'])


class DatabasePathTests(SimpleTestCase):
  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    self.dir = Path(tmp.name)

  def test_one_database_per_edition(self):
    self.assertEqual(editions.database_path(self.dir, '5e'), str(self.dir / 'db-5e.sqlite3'))
    self.assertEqual(editions.database_path(self.dir, '5.5e'), str(self.dir / 'db-5.5e.sqlite3'))

  def test_refuses_to_start_before_the_old_database_is_renamed(self):
    (self.dir / 'db.sqlite3').touch()
    with self.assertRaisesMessage(ImproperlyConfigured, 'Rename'):
      editions.database_path(self.dir, '5e')
    # Other editions never used the old name.
    editions.database_path(self.dir, '5.5e')
    (self.dir / 'db-5e.sqlite3').touch()
    editions.database_path(self.dir, '5e')
