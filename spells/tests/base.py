import json
from pathlib import Path

from django.test import TestCase

from spells.models import CasterClass, Spell, SpellSource

FIXTURE = json.loads((Path(__file__).parent / 'fixtures' / 'spells.json').read_text())


def load_fixture():
  """Create the fixture's classes, sources and spells (with their ids)."""
  for name in FIXTURE['classes']:
    CasterClass.objects.create(name=name)
  for name in FIXTURE['sources']:
    SpellSource.objects.create(name=name)
  for data in FIXTURE['spells']:
    data = dict(data)
    classes = data.pop('classes')
    source = data.pop('source')
    Spell.objects.create(**data, source_id=source).classes.set(classes)


class SpellDataTestCase(TestCase):
  """Loads fixtures/spells.json: four SRD spells plus one Xanathar's spell.

  Aid is id 1, as in production: the frontend's login check PATCHes
  /api/spells/1/ with {"name": "Aid"}.
  """

  @classmethod
  def setUpTestData(cls):
    load_fixture()

  @staticmethod
  def fixture_spell(name):
    return next(s for s in FIXTURE['spells'] if s['name'] == name)
