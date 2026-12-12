"""
The REST API the React frontend talks to (/api/spells/...).

These pin down the response shape and permissions so the upgrade and the
5e/5.5e split can't change them by accident.
"""
from django.conf import settings
from django.contrib.auth.models import User
from django.test import Client

from spells.models import CasterClass, Spell, data_version
from .base import SpellDataTestCase

SPELL_FIELDS = {
  'id', 'name', 'level', 'school', 'ritual', 'concentration', 'classes',
  'casting_time', 'range', 'components', 'duration', 'description', 'source',
}


class SpellListTests(SpellDataTestCase):
  def get_spells(self, query=''):
    response = self.client.get('/api/spells.json' + query)
    self.assertEqual(response.status_code, 200)
    return response.json()

  def test_lists_every_spell(self):
    names = {s['name'] for s in self.get_spells()}
    self.assertEqual(names, {'Aid', 'Fireball', 'Detect Magic', 'Sacred Flame', 'Absorb Elements'})

  def test_queries_do_not_grow_with_the_spell_count(self):
    # The spells, then every spell's classes at once.
    with self.assertNumQueries(2):
      self.get_spells()

  def test_spell_shape(self):
    spell = next(s for s in self.get_spells() if s['name'] == 'Detect Magic')
    self.assertEqual(set(spell), SPELL_FIELDS)
    self.assertEqual(spell['id'], 13)
    self.assertEqual(spell['level'], '1st')
    self.assertEqual(spell['school'], 'Divination')
    self.assertIs(spell['ritual'], True)
    self.assertIs(spell['concentration'], True)
    self.assertEqual(
      sorted(spell['classes']),
      ['Bard', 'Cleric', 'Druid', 'Paladin', 'Ranger', 'Sorcerer', 'Wizard'])
    self.assertEqual(spell['source'], 'phb')
    self.assertEqual(spell['casting_time'], '1 action')
    self.assertEqual(spell['range'], 'Self')
    self.assertEqual(spell['components'], 'V, S')
    self.assertEqual(spell['duration'], 'Up to 10 minutes')
    self.assertEqual(spell['description'], self.fixture_spell('Detect Magic')['description'])

  def test_ids_are_stable(self):
    """Saved spellbooks in localStorage refer to spells by id."""
    ids = {s['name']: s['id'] for s in self.get_spells()}
    self.assertEqual(ids, {
      'Aid': 1, 'Fireball': 8, 'Detect Magic': 13, 'Sacred Flame': 69, 'Absorb Elements': 370,
    })

  def test_detail(self):
    response = self.client.get('/api/spells/8/')
    self.assertEqual(response.status_code, 200)
    self.assertEqual(response.json()['name'], 'Fireball')

  def test_detail_missing(self):
    self.assertEqual(self.client.get('/api/spells/999/').status_code, 404)

  def test_api_root(self):
    response = self.client.get('/api/', HTTP_ACCEPT='application/json')
    self.assertEqual(response.status_code, 200)
    self.assertIn('spells', response.json())


class SpellFilterTests(SpellDataTestCase):
  """Query-string filters. These silently stopped working once already
  (filter_fields vs filterset_fields), so each one is checked."""

  def names(self, query):
    response = self.client.get('/api/spells.json?' + query)
    self.assertEqual(response.status_code, 200)
    return sorted(s['name'] for s in response.json())

  def test_source(self):
    self.assertEqual(self.names('source=xge'), ['Absorb Elements'])
    self.assertEqual(
      self.names('source=phb'), ['Aid', 'Detect Magic', 'Fireball', 'Sacred Flame'])

  def test_classes(self):
    self.assertEqual(self.names('classes=Bard'), ['Detect Magic'])

  def test_level(self):
    self.assertEqual(self.names('level=cantrip'), ['Sacred Flame'])

  def test_school(self):
    self.assertEqual(self.names('school=Evocation'), ['Fireball', 'Sacred Flame'])

  def test_ritual(self):
    self.assertEqual(self.names('ritual=true'), ['Detect Magic'])
    self.assertEqual(
      self.names('ritual=false'), ['Absorb Elements', 'Aid', 'Fireball', 'Sacred Flame'])

  def test_concentration(self):
    self.assertEqual(self.names('concentration=true'), ['Detect Magic'])

  def test_name(self):
    self.assertEqual(self.names('name=Fireball'), ['Fireball'])

  def test_combined(self):
    self.assertEqual(self.names('classes=Wizard&source=phb'), ['Detect Magic', 'Fireball'])


class AnonymousWriteTests(SpellDataTestCase):
  """Anyone may read; nobody may write without logging in."""

  def test_patch_forbidden(self):
    response = self.client.patch(
      '/api/spells/8/', {'name': 'Iceball'}, content_type='application/json')
    self.assertEqual(response.status_code, 403)
    self.assertEqual(Spell.objects.get(id=8).name, 'Fireball')

  def test_post_forbidden(self):
    response = self.client.post(
      '/api/spells.json', {'name': 'New'}, content_type='application/json')
    self.assertEqual(response.status_code, 403)
    self.assertEqual(Spell.objects.count(), 5)

  def test_delete_forbidden(self):
    self.assertEqual(self.client.delete('/api/spells/8/').status_code, 403)
    self.assertTrue(Spell.objects.filter(id=8).exists())

  def test_whoami(self):
    """Root.jsx decides whether to show the editing tabs with this request."""
    self.assertEqual(self.client.get('/api/whoami/').json(), {'authenticated': False})


class AdminWriteTests(SpellDataTestCase):
  """What the logged-in editing tabs do."""

  def setUp(self):
    self.admin = User.objects.create_superuser('admin', 'admin@example.com', 'pw')
    self.client.force_login(self.admin)

  def patch(self, spell_id, data, client=None, **extra):
    return (client or self.client).patch(
      f'/api/spells/{spell_id}/', data, content_type='application/json', **extra)

  def test_login_check_succeeds(self):
    response = self.patch(1, {'name': 'Aid'})
    self.assertEqual(response.status_code, 200)
    self.assertEqual(Spell.objects.get(id=1).name, 'Aid')

  def test_assign_classes(self):
    """SpellAssigner sends the full new class list."""
    response = self.patch(8, {'classes': ['Wizard', 'Bard']})
    self.assertEqual(response.status_code, 200)
    self.assertEqual(sorted(response.json()['classes']), ['Bard', 'Wizard'])
    self.assertEqual(
      sorted(Spell.objects.get(id=8).classes.values_list('name', flat=True)),
      ['Bard', 'Wizard'])

  def test_toggle_booleans(self):
    """SpellBooleanEditor flips ritual/concentration one at a time."""
    self.assertEqual(self.patch(8, {'ritual': True}).status_code, 200)
    self.assertEqual(self.patch(8, {'concentration': True}).status_code, 200)
    spell = Spell.objects.get(id=8)
    self.assertTrue(spell.ritual)
    self.assertTrue(spell.concentration)

  def test_edit_description(self):
    """SpellDescription saves the edited HTML; the response replaces the
    spell in the frontend's state, so it must be the full spell."""
    response = self.patch(8, {'description': '<p>Boom.</p>'})
    self.assertEqual(response.status_code, 200)
    self.assertEqual(set(response.json()), SPELL_FIELDS)
    self.assertEqual(Spell.objects.get(id=8).description, '<p>Boom.</p>')

  def test_unknown_class_rejected(self):
    response = self.patch(8, {'classes': ['Necromancer']})
    self.assertEqual(response.status_code, 400)

  def test_whoami(self):
    self.assertEqual(self.client.get('/api/whoami/').json(), {'authenticated': True})

  def test_csrf_required(self):
    """The frontend sends the CSRF cookie back as X-CSRFToken."""
    client = Client(enforce_csrf_checks=True)
    client.force_login(self.admin)
    self.assertEqual(self.patch(8, {'ritual': True}, client=client).status_code, 403)

    client.get('/admin/')  # renders a form, which sets the CSRF cookie
    token = client.cookies[settings.CSRF_COOKIE_NAME].value
    response = self.patch(8, {'ritual': True}, client=client, HTTP_X_CSRFTOKEN=token)
    self.assertEqual(response.status_code, 200)


class SpellListCacheTests(SpellDataTestCase):
  """The page fetches spells.json?v=<data_version()>, which browsers keep
  until the spells change."""

  def setUp(self):
    self.admin = User.objects.create_superuser('admin', 'admin@example.com', 'pw')

  def test_versioned_list_is_cached(self):
    response = self.client.get(f'/api/spells.json?v={data_version()}')
    self.assertEqual(response['Cache-Control'], 'public, max-age=31536000, immutable')
    self.assertEqual(len(response.json()), 5)

  def test_unversioned_list_is_not(self):
    self.assertFalse(self.client.get('/api/spells.json').has_header('Cache-Control'))

  def test_caching_can_be_turned_off(self):
    with self.settings(CACHE_SPELL_LIST=False):
      response = self.client.get(f'/api/spells.json?v={data_version()}')
    self.assertFalse(response.has_header('Cache-Control'))

  def test_list_does_not_vary_by_cookie(self):
    """Visitors' cookies change as they switch editions; a cached list
    that varied by them would rarely be reused."""
    self.client.force_login(self.admin)
    response = self.client.get(f'/api/spells.json?v={data_version()}')
    self.assertNotIn('Cookie', response.get('Vary', ''))

  def test_version_changes_with_the_spells(self):
    self.client.force_login(self.admin)
    versions = [data_version()]
    def changed():
      versions.append(data_version())
      return versions[-1] != versions[-2]

    self.client.get('/api/spells.json')
    self.assertFalse(changed())
    self.client.patch('/api/spells/8/', {'ritual': True}, content_type='application/json')
    self.assertTrue(changed())
    self.client.patch('/api/spells/8/', {'classes': ['Bard']}, content_type='application/json')
    self.assertTrue(changed())
    Spell.objects.get(id=1).classes.add('Bard')
    self.assertTrue(changed())
    CasterClass.objects.get(name='Bard').spell_set.remove(1)
    self.assertTrue(changed())
    Spell.objects.create(name='New', level='1st', school='Evocation', description='')
    self.assertTrue(changed())
    Spell.objects.get(name='New').delete()
    self.assertTrue(changed())
