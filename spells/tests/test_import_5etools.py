"""
The import_5etools command and the whole-spell helpers in spells/fivetools.py.

Spells here are invented, in 5etools' format (see test_fivetools.py).
"""
import io
import json
import tempfile
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase

from spells import fivetools as f
from spells.models import Spell, SpellSource, data_version


def make_spell(name, source='XPHB', **extra):
  return {
    'name': name, 'source': source, 'page': 200, 'level': 1, 'school': 'V',
    'time': [{'number': 1, 'unit': 'action'}],
    'range': {'type': 'point', 'distance': {'type': 'feet', 'amount': 30}},
    'components': {'v': True},
    'duration': [{'type': 'instant'}],
    'entries': [f'{name} does a thing.'],
    **extra,
  }


LOOKUP = {
  'xphb': {
    'glow worm': {
      'class': {'XPHB': {'Wizard': True, 'Bard': True},
                'PHB': {'Cleric': True},
                'XPHB2': {'Ranger': True}},
      'classVariant': {'XPHB': {'Druid': {'definedInSources': ['XGE']},
                                'Warlock': {'definedInSources': ['ABC']}}},
    },
    'pocket thunder': {'class': {'XPHB': {'Sorcerer': True, 'Monk': True}}},
  },
  'xge': {'old spark': {'class': {'XPHB': {'Wizard': True}}}},
}


class SpellHelperTests(SimpleTestCase):
  def test_spell_classes(self):
    spell = make_spell('Glow Worm')
    self.assertEqual(f.spell_classes(LOOKUP, spell, ['XPHB']), ['Bard', 'Wizard'])
    self.assertEqual(f.spell_classes(LOOKUP, spell, ['xphb', 'xge']), ['Bard', 'Druid', 'Wizard'])
    self.assertEqual(f.spell_classes(LOOKUP, make_spell('Unlisted'), ['XPHB']), [])

  def test_reprinted_in(self):
    spell = make_spell('Old Spark', 'XGE', reprintedAs=['Old Spark|XPHB'])
    self.assertIs(f.reprinted_in(spell, ['XPHB', 'XGE']), True)
    self.assertIs(f.reprinted_in(spell, ['PHB', 'XGE']), False)
    self.assertIs(f.reprinted_in(dict(spell, reprintedAs=[{'uid': 'Old Spark|XPHB'}]), ['XPHB']), True)
    self.assertIs(f.reprinted_in(make_spell('New'), ['XPHB']), False)

  def test_spell_fields(self):
    spell = make_spell('Glow Worm', meta={'ritual': True})
    fields = f.spell_fields(spell)
    self.assertEqual(fields['level'], '1st')
    self.assertEqual(fields['school'], 'Evocation')
    self.assertIs(fields['ritual'], True)
    self.assertEqual(fields['range'], '30 feet')
    self.assertEqual(fields['description'], '<p>Glow Worm does a thing.</p>')
    self.assertEqual(fields['page'], 200)
    self.assertEqual(fields['raw'], spell)


class ImportCommandTests(TestCase):
  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    self.dir = Path(tmp.name)
    (self.dir / 'lookup.json').write_text(json.dumps(LOOKUP))

  def run_import(self, spells, *args):
    path = self.dir / 'spells.json'
    path.write_text(json.dumps({'spell': spells}))
    out, err = io.StringIO(), io.StringIO()
    call_command('import_5etools', str(path), '--class-lookup', str(self.dir / 'lookup.json'),
                 '--books', 'XPHB,XGE', *args, stdout=out, stderr=err)
    return out.getvalue().strip(), err.getvalue()

  def classes(self, name):
    return sorted(Spell.objects.get(name=name).classes.values_list('name', flat=True))

  def test_creates_spells_sources_and_classes(self):
    out, err = self.run_import([make_spell('Glow Worm'), make_spell('Pocket Thunder')])
    self.assertEqual(out, '2 created, 0 updated, 0 unchanged, 0 skipped as reprinted')
    spell = Spell.objects.get(name='Glow Worm')
    self.assertEqual(spell.source.name, 'xphb')
    self.assertEqual(spell.source.full_name, "Player's Handbook (2024)")
    self.assertEqual(spell.casting_time, '1 action')
    self.assertEqual(self.classes('Glow Worm'), ['Bard', 'Druid', 'Wizard'])
    self.assertEqual(self.classes('Pocket Thunder'), ['Monk', 'Sorcerer'])

  def test_rerun_changes_nothing(self):
    spells = [make_spell('Glow Worm'), make_spell('Pocket Thunder')]
    self.run_import(spells)
    ids = dict(Spell.objects.values_list('name', 'id'))
    out, _ = self.run_import(spells)
    self.assertEqual(out, '0 created, 0 updated, 2 unchanged, 0 skipped as reprinted')
    self.assertEqual(dict(Spell.objects.values_list('name', 'id')), ids)

  def test_updates_in_place(self):
    self.run_import([make_spell('Glow Worm')])
    spell_id = Spell.objects.get(name='Glow Worm').id
    out, _ = self.run_import([make_spell('Glow Worm', level=2)], '--classes', 'Wizard')
    self.assertEqual(out, '0 created, 1 updated, 0 unchanged, 0 skipped as reprinted')
    spell = Spell.objects.get(name='Glow Worm')
    self.assertEqual((spell.id, spell.level), (spell_id, '2nd'))
    self.assertEqual(self.classes('Glow Worm'), ['Wizard'])

  def test_changes_the_data_version(self):
    """So browsers fetch the spell list again."""
    self.run_import([make_spell('Glow Worm')])
    version = data_version()
    self.run_import([make_spell('Glow Worm')])
    self.assertEqual(data_version(), version)
    self.run_import([make_spell('Glow Worm', level=2)])
    self.assertNotEqual(data_version(), version)
    version = data_version()
    self.run_import([make_spell('Glow Worm', level=2)], '--classes', 'Wizard')
    self.assertNotEqual(data_version(), version)

  def test_same_name_in_another_source_is_a_different_spell(self):
    SpellSource.objects.create(name='phb')
    existing = Spell.objects.create(name='Glow Worm', source_id='phb', level='1st',
                                    school='Evocation', description='Mine.')
    self.run_import([make_spell('Glow Worm')])
    existing.refresh_from_db()
    self.assertEqual(existing.description, 'Mine.')
    self.assertEqual(Spell.objects.filter(name='Glow Worm').count(), 2)

  def test_class_filter(self):
    self.run_import([make_spell('Pocket Thunder')], '--classes', 'Sorcerer,Wizard')
    self.assertEqual(self.classes('Pocket Thunder'), ['Sorcerer'])

  def test_warns_about_spells_without_classes(self):
    _, err = self.run_import([make_spell('Unlisted')])
    self.assertIn('Unlisted (XPHB): no classes', err)

  def test_skips_reprinted_spells(self):
    out, _ = self.run_import([make_spell('Old Spark', 'XGE', reprintedAs=['Old Spark|XPHB'])])
    self.assertEqual(out, '0 created, 0 updated, 0 unchanged, 1 skipped as reprinted')
    self.assertFalse(Spell.objects.exists())

  def test_source_filter(self):
    self.run_import([make_spell('Glow Worm'), make_spell('Other', 'XGE')], '--sources', 'xge')
    self.assertEqual(list(Spell.objects.values_list('name', flat=True)), ['Other'])

  def test_dry_run_saves_nothing(self):
    out, _ = self.run_import([make_spell('Glow Worm')], '--dry-run')
    self.assertEqual(out, 'Dry run, nothing saved: 1 created, 0 updated, 0 unchanged, '
                          '0 skipped as reprinted')
    self.assertFalse(Spell.objects.exists())
    self.assertFalse(SpellSource.objects.exists())

  def test_warns_about_unknown_tags(self):
    _, err = self.run_import([make_spell('Glow Worm', entries=['A {@mystery thing}.'])])
    self.assertIn('Glow Worm (XPHB): unknown tags shown as plain text: mystery', err)
    self.assertEqual(Spell.objects.get().description, '<p>A thing.</p>')

  def test_conversion_error_imports_nothing(self):
    bad = make_spell('Broken', range={'type': 'wobble', 'distance': {'type': 'feet', 'amount': 5}})
    with self.assertRaisesMessage(CommandError, 'Broken (XPHB)'):
      self.run_import([make_spell('Glow Worm'), bad])
    self.assertFalse(Spell.objects.exists())
