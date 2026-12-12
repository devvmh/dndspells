from __future__ import unicode_literals

from django.db.models import *
from django.db.models.signals import m2m_changed
from django.dispatch import receiver
from django.utils import timezone

class CasterClass(Model):
  ARTIFICER = 'Artificer'
  BARD = 'Bard'
  CLERIC = 'Cleric'
  DRUID = 'Druid'
  PALADIN = 'Paladin'
  RANGER = 'Ranger'
  SORCERER = 'Sorcerer'
  WARLOCK = 'Warlock'
  WIZARD = 'Wizard'
  CLASSES = (
    (ARTIFICER, 'Artificer'),
    (BARD, 'Bard'),
    (CLERIC, 'Cleric'),
    (DRUID, 'Druid'),
    (PALADIN, 'Paladin'),
    (RANGER, 'Ranger'),
    (SORCERER, 'Sorcerer'),
    (WARLOCK, 'Warlock'),
    (WIZARD, 'Wizard')
  )
  name = CharField(max_length=255, primary_key=True)
  def __str__(self): return self.name

class SpellSource(Model):
  PHB = 'phb'
  XGE = 'xge'
  TCE = 'tce'
  KPDM = 'kpdm'
  SOURCES = (
    (PHB, "Player's Handbook"),
    (XGE, "Xanathar's Guide to Everything"),
    (TCE, "Tasha's Cauldron of Everything"),
    (KPDM, "Kobold Press Deep Magic")
  )
  name = CharField(max_length=255, primary_key=True)  # 5etools code, lowercase
  full_name = CharField(max_length=255, blank=True)
  def __str__(self): return self.name

class Spell(Model):
  SCHOOLS = [(x,x) for x in ['Abjuration', 'Conjuration', 'Divination',
                             'Enchantment', 'Evocation', 'Illusion',
                             'Necromancy', 'Transmutation']]
  LEVELS = [(x,x) for x in ['cantrip', '1st', '2nd', '3rd', '4th', '5th',
                            '6th', '7th', '8th', '9th']]
  name = CharField(max_length=255)
  level = CharField(max_length=255, choices=LEVELS)
  school = CharField(max_length=255, choices=SCHOOLS)
  ritual = BooleanField(default=False)
  concentration = BooleanField(default=False)
  classes = ManyToManyField('CasterClass', blank=True)
  source = ForeignKey(SpellSource, on_delete=CASCADE, default='phb')
  casting_time = CharField(max_length=255)
  range = CharField(max_length=255)
  components = CharField(max_length=2048)
  duration = CharField(max_length=255)
  description = TextField()
  page = PositiveIntegerField(null=True, blank=True)
  raw = JSONField(null=True, blank=True)  # the 5etools entry, for imported spells
  # When the spell or its classes last changed. Browsers cache the spell list
  # until one of these changes (see data_version).
  updated = DateTimeField(auto_now=True)

  class Meta:
    constraints = [
      UniqueConstraint(fields=['source', 'name'], name='unique_spell_per_source'),
    ]

  def __str__(self): return self.name


def data_version():
  """Changes whenever a spell is added, changed or deleted."""
  latest = Spell.objects.aggregate(count=Count('id'), updated=Max('updated'))
  updated = latest['updated'].timestamp() if latest['updated'] else 0
  return f"{latest['count']}.{int(updated * 1_000_000)}"


@receiver(m2m_changed, sender=Spell.classes.through)
def classes_changed(sender, instance, action, reverse, pk_set, **kwargs):
  """Changing a spell's classes doesn't save the spell, so mark it updated."""
  if not action.startswith('post_'):
    return
  if not reverse:
    spells = Spell.objects.filter(pk=instance.pk)
  elif pk_set:
    spells = Spell.objects.filter(pk__in=pk_set)
  else:  # a class's spells were cleared, and which ones isn't known
    spells = Spell.objects.all()
  spells.update(updated=timezone.now())
