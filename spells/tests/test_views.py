import json
import re
from io import StringIO

from django.core.management import call_command
from django.core.handlers.wsgi import WSGIHandler
from django.test import RequestFactory, TestCase

from spells.models import CasterClass, SpellSource, data_version
from .base import FIXTURE, SpellDataTestCase


class IndexPageTests(SpellDataTestCase):
  def test_renders(self):
    response = self.client.get('/')
    self.assertEqual(response.status_code, 200)
    self.assertTemplateUsed(response, 'index.html')
    self.assertContains(response, '<div id="root"></div>', html=True)

  def app_config(self, html=None):
    """The settings js/src/config.js reads from the page."""
    html = html or self.client.get('/').content.decode()
    match = re.search(r'<script id="app-config" type="application/json">(.*?)</script>', html)
    self.assertIsNotNone(match)
    return json.loads(match.group(1))

  def test_passes_config_to_frontend(self):
    config = self.app_config()
    self.assertEqual(config['edition'], '5e')
    self.assertEqual(config['apiBase'], '/api/')
    self.assertEqual(config['adminBase'], '/admin/')
    self.assertEqual(config['csrfCookieName'], 'csrftoken_5e')
    self.assertEqual([c['name'] for c in config['classes']], sorted(FIXTURE['classes']))
    self.assertEqual(config['defaultSources'], ['phb'])
    self.assertEqual(config['dataVersion'], data_version())

  def test_paths_include_the_url_prefix(self):
    """Under /5e/, the web server passes the prefix as SCRIPT_NAME."""
    # The test client ignores SCRIPT_NAME, so go through the real WSGI handler.
    environ = RequestFactory().get('/', SCRIPT_NAME='/5e', PATH_INFO='/').environ
    body = b''.join(WSGIHandler()(environ, lambda status, headers: None))
    config = self.app_config(body.decode())
    self.assertEqual(config['apiBase'], '/5e/api/')
    self.assertEqual(config['adminBase'], '/5e/admin/')

  def test_sources_in_the_editions_order(self):
    SpellSource.objects.create(name='abc')
    self.assertEqual(self.app_config()['sources'], ['phb', 'xge', 'tce', 'abc', 'kpdm'])

  def test_classes_in_alphabetical_order(self):
    """Not the order the classes were created in, which an import decides."""
    CasterClass.objects.create(name='Alchemist')
    self.assertEqual(self.app_config()['classes'][0], {'name': 'Alchemist'})

  def test_no_data_version_when_caching_is_off(self):
    with self.settings(CACHE_SPELL_LIST=False):
      self.assertIsNone(self.app_config()['dataVersion'])

  def test_editions_for_the_switcher(self):
    self.assertEqual(self.app_config()['editions'],
                     [{'slug': '5e', 'label': '5e (2014)', 'path': '/5e/'}])
    with self.settings(ACTIVE_EDITIONS=['5e', '5.5e']):
      self.assertEqual([e['path'] for e in self.app_config()['editions']], ['/5e/', '/5.5e/'])

  def test_cookie_names(self):
    """Each edition's app has its own cookies, since they share a host."""
    self.client.get('/admin/login/')
    self.assertIn('csrftoken_5e', self.client.cookies)
    self.assertNotIn('csrftoken', self.client.cookies)

  def test_remembers_the_edition(self):
    """For the web server to send a returning visitor at / back here."""
    cookie = self.client.get('/').cookies['edition']
    self.assertEqual(cookie.value, '5e')
    self.assertEqual(cookie['path'], '/')
    self.assertEqual(cookie['max-age'], 365 * 24 * 60 * 60)
    self.assertEqual(cookie['samesite'], 'Lax')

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
