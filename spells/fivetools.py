"""
Convert 5etools spell entries (https://5e.tools JSON) into this site's fields.

Display strings (casting time, range, components, duration) come out as plain
text in the same style as the existing spells ("1 action", "Self (30 foot
radius)", "Up to 1 minute"). Descriptions come out as HTML.

Pure functions only, so the importer and the tests can share them.
"""
import html
import re

LEVELS = ['cantrip', '1st', '2nd', '3rd', '4th', '5th', '6th', '7th', '8th', '9th']

SCHOOLS = {
  'A': 'Abjuration', 'C': 'Conjuration', 'D': 'Divination', 'E': 'Enchantment',
  'V': 'Evocation', 'I': 'Illusion', 'N': 'Necromancy', 'T': 'Transmutation',
}


def level_name(level):
  return LEVELS[level]


def school_name(code):
  return SCHOOLS[code]


# Inline tags: {@tag text|more|display}. The regex only matches tags with no
# other tag inside, so nested tags are expanded innermost first.
TAG = re.compile(r'\{@(\w+) ?([^{}]*)\}')

# Tags whose display text is the first part, unless noted in tag_text.
KNOWN_TAGS = {
  'action', 'b', 'bold', 'book', 'chance', 'classFeature', 'condition',
  'creature', 'd20', 'damage', 'dc', 'dice', 'filter', 'hazard', 'hit', 'i',
  'italic', 'item', 'note', 'quickref', 'race', 'scaledamage', 'scaledice',
  'sense', 'skill', 'spell', 'status', 'variantrule',
}


def _part(parts, i):
  return parts[i] if len(parts) > i and parts[i] else None


def tag_text(tag, args, as_html):
  parts = args.split('|')
  first = parts[0]
  if tag in ('b', 'bold'):
    return f'<strong>{first}</strong>' if as_html else first
  if tag in ('i', 'italic'):
    return f'<em>{first}</em>' if as_html else first
  if tag in ('dice', 'damage'):
    return _part(parts, 1) or first
  if tag in ('scaledice', 'scaledamage'):
    return _part(parts, 2) or first
  if tag in ('hit', 'd20'):
    return first if first[:1] in '+-' else '+' + first
  if tag == 'dc':
    return 'DC ' + first
  if tag == 'chance':
    return _part(parts, 1) or first + ' percent'
  if tag == 'quickref':
    return _part(parts, 4) or first
  if tag == 'classFeature':
    return _part(parts, 5) or first
  if tag in ('book', 'filter', 'note'):
    return first
  # Links to other entries: {@spell name|source|display}. Some names carry
  # a qualifier, as in "Sphere [Area of Effect]".
  return _part(parts, 2) or re.sub(r' \[[^\]]*\]$', '', first)


def _expand(text, as_html):
  while True:
    expanded = TAG.sub(lambda m: tag_text(m.group(1), m.group(2), as_html), text)
    if expanded == text:
      return text
    text = expanded


def plain(text):
  """5etools text with its tags replaced by their display text."""
  return _expand(text, as_html=False)


def inline_html(text):
  return _expand(html.escape(text, quote=False), as_html=True)


def unknown_tags(entry):
  """Names of tags anywhere in entry (any JSON value) that tag_text doesn't know."""
  if isinstance(entry, str):
    return {tag for tag, _ in re.findall(r'\{@(\w+) ?([^{}]*)', entry)} - KNOWN_TAGS
  if isinstance(entry, list):
    return set().union(*(unknown_tags(e) for e in entry))
  if isinstance(entry, dict):
    return set().union(*(unknown_tags(e) for e in entry.values()))
  return set()


# Block entries

def _titled(name, entries):
  """A named block: "<strong>Name.</strong>" runs into its first paragraph."""
  title = name if name[-1:] in '.!?:' else name + '.'
  if entries and isinstance(entries[0], str):
    return (f'<p><strong>{inline_html(title)}</strong> {inline_html(entries[0])}</p>'
            + entries_html(entries[1:]))
  return f'<p><strong>{inline_html(name)}</strong></p>' + entries_html(entries)


def _list_item(item):
  if isinstance(item, str):
    return f'<li>{inline_html(item)}</li>'
  entries = item.get('entries') or [item['entry']]
  if item.get('name'):
    body = _titled(item['name'], entries)
    # One paragraph inside an <li> is just its text.
    if body.count('<p>') == 1 and body.startswith('<p>') and body.endswith('</p>'):
      body = body[3:-4]
    return f'<li>{body}</li>'
  return f'<li>{entries_html(entries)}</li>'


def _cell(cell):
  if isinstance(cell, str):
    return inline_html(cell)
  if cell.get('type') == 'cell':
    roll = cell['roll']
    if 'exact' in roll:
      return str(roll['exact'])
    if roll.get('pad'):
      # d100 tables as printed: 01-05, ..., 96-00.
      return '-'.join(f'{n % 100:02d}' for n in (roll['min'], roll['max']))
    return f"{roll['min']}-{roll['max']}"
  return entries_html([cell])


def _table(table):
  out = ''
  if table.get('caption'):
    out += f"<p><strong>{inline_html(table['caption'])}</strong></p>"
  out += '<table class="table table-condensed table-striped">'
  if table.get('colLabels'):
    out += ('<thead><tr>'
            + ''.join(f'<th>{inline_html(label)}</th>' for label in table['colLabels'])
            + '</tr></thead>')
  out += '<tbody>'
  for row in table['rows']:
    out += '<tr>' + ''.join(f'<td>{_cell(cell)}</td>' for cell in row) + '</tr>'
  return out + '</tbody></table>'


def entry_html(entry):
  if isinstance(entry, str):
    return f'<p>{inline_html(entry)}</p>'
  kind = entry.get('type')
  if kind in ('entries', 'inset', 'section'):
    if entry.get('name'):
      return _titled(entry['name'], entry['entries'])
    return entries_html(entry['entries'])
  if kind == 'list':
    return '<ul>' + ''.join(_list_item(item) for item in entry['items']) + '</ul>'
  if kind == 'table':
    return _table(entry)
  raise ValueError(f'unsupported 5etools entry type: {kind!r}')


def entries_html(entries):
  return ''.join(entry_html(e) for e in entries)


def description_html(spell):
  return entries_html(spell['entries']) + entries_html(spell.get('entriesHigherLevel', []))


# Display strings

def _count(amount, singular, plural=None):
  return f'{amount} {singular if amount == 1 else plural or singular + "s"}'


TIME_UNITS = {
  'action': 'action', 'bonus': 'bonus action', 'reaction': 'reaction',
  'round': 'round', 'minute': 'minute', 'hour': 'hour',
}


def casting_time(times):
  texts = []
  for time in times:
    text = _count(time['number'], TIME_UNITS[time['unit']])
    if time.get('note'):
      text += f" ({plain(time['note'])})"
    if time.get('condition'):
      text += ', ' + plain(time['condition'])
    texts.append(text)
  return ' or '.join(texts)


def _distance(distance):
  unit = distance['type']
  if unit == 'feet':
    return _count(distance['amount'], 'foot', 'feet')
  if unit == 'miles':
    return _count(distance['amount'], 'mile')
  raise ValueError(f'unsupported 5etools distance: {unit!r}')


RANGE_WORDS = {'self': 'Self', 'touch': 'Touch', 'sight': 'Sight', 'unlimited': 'Unlimited'}
AREAS = {'radius', 'sphere', 'cone', 'line', 'cube', 'hemisphere', 'emanation', 'cylinder'}


def range_text(rng):
  kind = rng['type']
  if kind == 'special':
    return 'Special'
  distance = rng['distance']
  if kind == 'point':
    return RANGE_WORDS.get(distance['type']) or _distance(distance)
  if kind in AREAS:
    # "Self (30 foot radius)": the size reads as an adjective.
    amount, unit = _distance(distance).split(' ')
    unit = {'feet': 'foot', 'miles': 'mile'}.get(unit, unit)
    return f'Self ({amount} {unit} {kind})'
  raise ValueError(f'unsupported 5etools range: {kind!r}')


def components_text(components):
  parts = [letter.upper() for letter in 'vs' if components.get(letter)]
  material = components.get('m')
  if isinstance(material, dict):
    material = material['text']
  if isinstance(material, str):
    parts.append(f'M ({plain(material)})')
  elif material:
    parts.append('M')
  if components.get('r'):
    parts.append('R')
  return ', '.join(parts)


DURATION_ENDS = {'dispel': 'dispelled', 'trigger': 'triggered', 'discharge': 'discharged'}


def _duration(duration):
  kind = duration['type']
  if kind == 'instant':
    return 'Instantaneous'
  if kind == 'timed':
    length = duration['duration']
    text = _count(length['amount'], length['type'])
    # The site shows concentration separately ("Concentration, Up to 1 minute").
    if duration.get('concentration') or length.get('upTo'):
      text = 'Up to ' + text
    return text
  if kind == 'permanent':
    if duration.get('ends'):
      return 'Until ' + ' or '.join(DURATION_ENDS[end] for end in duration['ends'])
    return 'Permanent'
  if kind == 'special':
    return 'Special'
  raise ValueError(f'unsupported 5etools duration: {kind!r}')


def duration_text(durations):
  return ' or '.join(_duration(d) for d in durations)


def is_concentration(durations):
  return any(d.get('concentration') for d in durations)


def is_ritual(spell):
  return bool(spell.get('meta', {}).get('ritual'))


# Whole spells

SOURCE_NAMES = {
  'PHB': "Player's Handbook",
  'XPHB': "Player's Handbook (2024)",
  'XGE': "Xanathar's Guide to Everything",
  'TCE': "Tasha's Cauldron of Everything",
}


def spell_fields(spell):
  """The Spell model's fields for a 5etools spell, except source and classes."""
  return {
    'name': spell['name'],
    'level': level_name(spell['level']),
    'school': school_name(spell['school']),
    'ritual': is_ritual(spell),
    'concentration': is_concentration(spell['duration']),
    'casting_time': casting_time(spell['time']),
    'range': range_text(spell['range']),
    'components': components_text(spell['components']),
    'duration': duration_text(spell['duration']),
    'description': description_html(spell),
    'page': spell.get('page'),
    'raw': spell,
  }


def reprinted_in(spell, books):
  """True if one of books reprints spell ({"reprintedAs": ["Name|XPHB"]})."""
  books = {b.upper() for b in books}
  for reprint in spell.get('reprintedAs', []):
    uid = reprint if isinstance(reprint, str) else reprint['uid']
    if uid.partition('|')[2].upper() in books:
      return True
  return False


def spell_classes(lookup, spell, books):
  """
  Names of the classes that have spell on their list, using only books.

  lookup is 5etools' gendata-spell-source-lookup.json. Under "class" it lists
  classes whose own book includes the spell; under "classVariant", spells
  another book adds to a class's list ({"definedInSources": ["XGE"]}). A class
  counts if its book is in books, and so is every book that adds the spell.
  """
  books = {b.upper() for b in books}
  entry = lookup.get(spell['source'].lower(), {}).get(spell['name'].lower(), {})
  names = set()
  for kind in ('class', 'classVariant'):
    for class_book, classes in entry.get(kind, {}).items():
      if class_book.upper() not in books:
        continue
      for name, how in classes.items():
        if how is True or {b.upper() for b in how.get('definedInSources', [])} <= books:
          names.add(name)
  return sorted(names)
