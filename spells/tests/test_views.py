import json
import re
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from .base import FIXTURE, SpellDataTestCase


class IndexPageTests(SpellDataTestCase):
  def test_renders(self):
    response = self.client.get('/')
    self.assertEqual(response.status_code, 200)
    self.assertTemplateUsed(response, 'index.html')
    self.assertContains(response, '<div id="root"></div>', html=True)

  def test_passes_classes_to_frontend(self):
    """index.jsx reads window.classes as a list of {name: ...} objects."""
    response = self.client.get('/')
    match = re.search(r'var classes = (\[.*?\])</script>', response.content.decode())
    self.assertIsNotNone(match)
    self.assertEqual(
      sorted(c['name'] for c in json.loads(match.group(1))),
      FIXTURE['classes'])

  def test_includes_webpack_bundle(self):
    response = self.client.get('/')
    self.assertContains(response, 'src="/static/main-test.js"')

  def test_shared_spell_link(self):
    """Search links shared as /?spell=<name> must keep working."""
    self.assertEqual(self.client.get('/?spell=Aid').status_code, 200)


class AdminTests(TestCase):
  def test_login_page(self):
    self.assertEqual(self.client.get('/admin/login/').status_code, 200)

  def test_requires_login(self):
    response = self.client.get('/admin/spells/spell/')
    self.assertEqual(response.status_code, 302)
    self.assertIn('/admin/login/', response['Location'])


class MigrationTests(TestCase):
  def test_models_match_migrations(self):
    out = StringIO()
    try:
      call_command('makemigrations', '--check', '--dry-run', stdout=out)
    except SystemExit:
      self.fail('Models have changes without a migration:\n' + out.getvalue())
