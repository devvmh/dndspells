"""
The 5etools converter (spells/fivetools.py).

Inputs are invented text in 5etools' format, never copied from 5etools data
(see R17 in the migration notes: no non-open data in the repo).
"""
from django.test import SimpleTestCase

from spells import fivetools as f


class TagTests(SimpleTestCase):
  def assertTag(self, text, expected):
    self.assertEqual(f.plain(text), expected)

  def test_links_show_their_name(self):
    self.assertTag('{@spell glow worm}', 'glow worm')
    self.assertTag('{@spell glow worm|XPHB}', 'glow worm')
    self.assertTag('{@condition Dazzled|XPHB}', 'Dazzled')
    self.assertTag('{@creature Pocket Newt|XMM}', 'Pocket Newt')
    for tag in ['action', 'hazard', 'item', 'race', 'sense', 'skill', 'status']:
      self.assertTag(f'{{@{tag} Thing|XPHB}}', 'Thing')

  def test_links_prefer_display_text(self):
    self.assertTag('{@spell glow worm|XPHB|the worm}', 'the worm')
    self.assertTag('{@variantrule Blob [Area of Effect]|XPHB|Blob}', 'Blob')

  def test_variantrule_drops_its_qualifier(self):
    self.assertTag('{@variantrule Blob [Area of Effect]|XPHB}', 'Blob')

  def test_dice(self):
    self.assertTag('{@damage 3d4}', '3d4')
    self.assertTag('{@dice 1d6}', '1d6')
    self.assertTag('{@dice 1d6|one die}', 'one die')
    self.assertTag('{@scaledamage 3d4|2-9|1d4}', '1d4')
    self.assertTag('{@scaledice 2d4|1-9|2d4}', '2d4')

  def test_modifiers(self):
    self.assertTag('{@hit 4}', '+4')
    self.assertTag('{@hit +4}', '+4')
    self.assertTag('{@d20 -1}', '-1')
    self.assertTag('{@dc 13}', 'DC 13')

  def test_chance(self):
    self.assertTag('{@chance 40}', '40 percent')
    self.assertTag('{@chance 40|two in five}', 'two in five')
    self.assertTag('{@chance 40|||Lucky!|Unlucky}', '40 percent')

  def test_first_part_tags(self):
    self.assertTag('{@book Tome of Things|TOT}', 'Tome of Things')
    self.assertTag('{@filter small beast|bestiary|size=S}', 'small beast')
    self.assertTag('{@note Ask your DM.}', 'Ask your DM.')

  def test_quickref_and_class_feature_display(self):
    self.assertTag('{@quickref Shelter||3}', 'Shelter')
    self.assertTag('{@quickref Shelter||3||partial shelter}', 'partial shelter')
    self.assertTag('{@classFeature Keen Eye|Scout|ABC|2}', 'Keen Eye')
    self.assertTag('{@classFeature Keen Eye|Scout|ABC|2||sharp eyes}', 'sharp eyes')

  def test_emphasis(self):
    self.assertTag('{@b Bold} and {@i italic}', 'Bold and italic')
    self.assertEqual(f.inline_html('{@b Bold} and {@italic italic}'),
                     '<strong>Bold</strong> and <em>italic</em>')

  def test_nested_tags(self):
    self.assertEqual(f.inline_html('{@i see {@spell glow worm|XPHB}}'), '<em>see glow worm</em>')

  def test_html_is_escaped(self):
    self.assertEqual(f.inline_html('a < b & {@b c}'), 'a &lt; b &amp; <strong>c</strong>')

  def test_unknown_tags(self):
    entry = {'entries': ['{@spell a}', {'items': ['{@mystery b|c}', '{@b {@oddity d}}']}]}
    self.assertEqual(f.unknown_tags(entry), {'mystery', 'oddity'})
    self.assertEqual(f.plain('{@mystery shown|XYZ}'), 'shown')


class EntryTests(SimpleTestCase):
  def test_paragraphs(self):
    self.assertEqual(f.entries_html(['One.', 'Two.']), '<p>One.</p><p>Two.</p>')

  def test_named_entries(self):
    entry = {'type': 'entries', 'name': 'Sparks', 'entries': ['They fly.', 'They fade.']}
    self.assertEqual(f.entry_html(entry),
                     '<p><strong>Sparks.</strong> They fly.</p><p>They fade.</p>')

  def test_named_entries_keep_their_punctuation(self):
    entry = {'type': 'entries', 'name': 'Failure:', 'entries': ['Nothing happens.']}
    self.assertEqual(f.entry_html(entry), '<p><strong>Failure:</strong> Nothing happens.</p>')

  def test_named_entries_starting_with_a_block(self):
    entry = {'type': 'inset', 'name': 'Notes', 'entries': [{'type': 'list', 'items': ['x']}]}
    self.assertEqual(f.entry_html(entry), '<p><strong>Notes</strong></p><ul><li>x</li></ul>')

  def test_unnamed_entries(self):
    entry = {'type': 'section', 'entries': ['Plain.']}
    self.assertEqual(f.entry_html(entry), '<p>Plain.</p>')

  def test_list(self):
    entry = {'type': 'list', 'items': [
      'A {@b loud} hum.',
      {'type': 'item', 'name': 'Glow', 'entries': ['A soft light.']},
      {'type': 'item', 'name': 'Chime', 'entries': ['A bell.', 'Then quiet.']},
    ]}
    self.assertEqual(f.entry_html(entry),
                     '<ul><li>A <strong>loud</strong> hum.</li>'
                     '<li><strong>Glow.</strong> A soft light.</li>'
                     '<li><p><strong>Chime.</strong> A bell.</p><p>Then quiet.</p></li></ul>')

  def test_table(self):
    entry = {
      'type': 'table', 'caption': 'Weather', 'colLabels': ['d6', 'Sky'],
      'rows': [
        [{'type': 'cell', 'roll': {'min': 1, 'max': 3}}, 'Clear'],
        [{'type': 'cell', 'roll': {'exact': 4}}, 'Rain'],
        [{'type': 'cell', 'roll': {'min': 96, 'max': 100, 'pad': True}}, '{@i Snow}'],
      ],
    }
    self.assertEqual(f.entry_html(entry),
                     '<p><strong>Weather</strong></p>'
                     '<table class="table table-condensed table-striped">'
                     '<thead><tr><th>d6</th><th>Sky</th></tr></thead><tbody>'
                     '<tr><td>1-3</td><td>Clear</td></tr>'
                     '<tr><td>4</td><td>Rain</td></tr>'
                     '<tr><td>96-00</td><td><em>Snow</em></td></tr>'
                     '</tbody></table>')

  def test_table_without_caption_or_labels(self):
    self.assertEqual(f.entry_html({'type': 'table', 'rows': [['a']]}),
                     '<table class="table table-condensed table-striped">'
                     '<tbody><tr><td>a</td></tr></tbody></table>')

  def test_unsupported_type(self):
    with self.assertRaisesMessage(ValueError, "'gallery'"):
      f.entry_html({'type': 'gallery'})

  def test_description_appends_higher_levels(self):
    spell = {
      'entries': ['A spark.'],
      'entriesHigherLevel': [{'type': 'entries', 'name': 'Using a Higher-Level Spell Slot',
                              'entries': ['It grows by {@scaledamage 1d4|1-9|1d4}.']}],
    }
    self.assertEqual(f.description_html(spell),
                     '<p>A spark.</p><p><strong>Using a Higher-Level Spell Slot.</strong>'
                     ' It grows by 1d4.</p>')
    self.assertEqual(f.description_html({'entries': ['A spark.']}), '<p>A spark.</p>')


class DisplayStringTests(SimpleTestCase):
  def test_level_and_school(self):
    self.assertEqual(f.level_name(0), 'cantrip')
    self.assertEqual(f.level_name(3), '3rd')
    self.assertEqual(f.school_name('V'), 'Evocation')
    self.assertEqual(f.school_name('N'), 'Necromancy')

  def test_casting_time(self):
    self.assertEqual(f.casting_time([{'number': 1, 'unit': 'action'}]), '1 action')
    self.assertEqual(f.casting_time([{'number': 1, 'unit': 'bonus'}]), '1 bonus action')
    self.assertEqual(f.casting_time([{'number': 10, 'unit': 'minute'}]), '10 minutes')
    self.assertEqual(f.casting_time([{'number': 1, 'unit': 'hour'}]), '1 hour')
    self.assertEqual(
      f.casting_time([{'number': 1, 'unit': 'reaction',
                       'condition': 'which you take when a {@creature newt} sneezes'}]),
      '1 reaction, which you take when a newt sneezes')
    self.assertEqual(
      f.casting_time([{'number': 1, 'unit': 'action', 'note': 'Quick'},
                      {'number': 8, 'unit': 'hour', 'note': 'Slow'}]),
      '1 action (Quick) or 8 hours (Slow)')

  def test_range(self):
    def rng(kind, distance=None, amount=None):
      r = {'type': kind}
      if distance:
        r['distance'] = {'type': distance, 'amount': amount}
      return f.range_text(r)
    self.assertEqual(rng('point', 'feet', 60), '60 feet')
    self.assertEqual(rng('point', 'feet', 1), '1 foot')
    self.assertEqual(rng('point', 'miles', 1), '1 mile')
    self.assertEqual(rng('point', 'miles', 500), '500 miles')
    self.assertEqual(rng('point', 'self'), 'Self')
    self.assertEqual(rng('point', 'touch'), 'Touch')
    self.assertEqual(rng('point', 'sight'), 'Sight')
    self.assertEqual(rng('point', 'unlimited'), 'Unlimited')
    self.assertEqual(rng('radius', 'feet', 30), 'Self (30 foot radius)')
    self.assertEqual(rng('cone', 'feet', 15), 'Self (15 foot cone)')
    self.assertEqual(rng('emanation', 'feet', 10), 'Self (10 foot emanation)')
    self.assertEqual(rng('sphere', 'miles', 5), 'Self (5 mile sphere)')
    self.assertEqual(rng('special'), 'Special')
    with self.assertRaises(ValueError):
      rng('wobble', 'feet', 5)

  def test_components(self):
    self.assertEqual(f.components_text({'v': True, 's': True}), 'V, S')
    self.assertEqual(f.components_text({'s': True}), 'S')
    self.assertEqual(f.components_text({'v': True, 'm': 'a {@item pebble|XPHB}'}), 'V, M (a pebble)')
    self.assertEqual(
      f.components_text({'v': True, 's': True,
                         'm': {'text': 'a ruby worth 50+ GP', 'cost': 5000, 'consume': True}}),
      'V, S, M (a ruby worth 50+ GP)')
    self.assertEqual(f.components_text({'v': True, 'm': True, 'r': True}), 'V, M, R')

  def test_duration(self):
    self.assertEqual(f.duration_text([{'type': 'instant'}]), 'Instantaneous')
    self.assertEqual(
      f.duration_text([{'type': 'timed', 'duration': {'type': 'hour', 'amount': 8}}]), '8 hours')
    self.assertEqual(
      f.duration_text([{'type': 'timed', 'duration': {'type': 'round', 'amount': 1}}]), '1 round')
    self.assertEqual(
      f.duration_text([{'type': 'timed', 'concentration': True,
                        'duration': {'type': 'minute', 'amount': 1}}]),
      'Up to 1 minute')
    self.assertEqual(
      f.duration_text([{'type': 'timed', 'duration': {'type': 'day', 'amount': 1, 'upTo': True}}]),
      'Up to 1 day')
    self.assertEqual(f.duration_text([{'type': 'permanent', 'ends': ['dispel']}]), 'Until dispelled')
    self.assertEqual(f.duration_text([{'type': 'permanent', 'ends': ['dispel', 'trigger']}]),
                     'Until dispelled or triggered')
    self.assertEqual(f.duration_text([{'type': 'permanent'}]), 'Permanent')
    self.assertEqual(f.duration_text([{'type': 'special'}]), 'Special')
    self.assertEqual(
      f.duration_text([{'type': 'instant'},
                       {'type': 'timed', 'duration': {'type': 'hour', 'amount': 1}}]),
      'Instantaneous or 1 hour')

  def test_concentration_and_ritual(self):
    timed = {'type': 'timed', 'duration': {'type': 'minute', 'amount': 1}}
    self.assertIs(f.is_concentration([timed]), False)
    self.assertIs(f.is_concentration([dict(timed, concentration=True)]), True)
    self.assertIs(f.is_ritual({}), False)
    self.assertIs(f.is_ritual({'meta': {'ritual': True}}), True)
