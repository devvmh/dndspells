import json

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from spells import fivetools
from spells.models import CasterClass, Spell, SpellSource


class Rollback(Exception):
  pass


class Command(BaseCommand):
  help = ('Create or update spells from 5etools spell files. Spells are matched '
          'by source and name, so re-running keeps ids and adds no duplicates. '
          'Spells that are not in the files are left alone.')

  def add_arguments(self, parser):
    parser.add_argument('files', nargs='+', help='5etools spell files, e.g. spells-xphb.json')
    parser.add_argument('--class-lookup', required=True,
                        help="5etools' generated/gendata-spell-source-lookup.json")
    parser.add_argument('--books', required=True,
                        help='Comma-separated 5etools book codes whose class spell lists '
                             'count, e.g. PHB,XGE,TCE or XPHB,XGE,TCE')
    parser.add_argument('--classes',
                        help='Comma-separated class names to keep (default: every class '
                             'in the lookup, which includes odd ones like Monk)')
    parser.add_argument('--sources',
                        help='Comma-separated 5etools source codes to import (default: all)')
    parser.add_argument('--dry-run', action='store_true',
                        help='Report what would change, then roll back.')

  def handle(self, *args, **options):
    with open(options['class_lookup']) as f:
      lookup = json.load(f)
    books = options['books'].split(',')
    sources = options['sources'] and {s.upper() for s in options['sources'].split(',')}
    keep_classes = options['classes'] and set(options['classes'].split(','))

    # Convert everything before touching the database, so a spell the
    # converter can't handle stops the whole import.
    spells, errors, reprinted = [], [], 0
    for path in options['files']:
      with open(path) as f:
        for raw in json.load(f)['spell']:
          if sources and raw['source'].upper() not in sources:
            continue
          # e.g. Xanathar's spells that the 2024 Player's Handbook reprints.
          if fivetools.reprinted_in(raw, books):
            reprinted += 1
            continue
          label = f"{raw['name']} ({raw['source']})"
          try:
            fields = fivetools.spell_fields(raw)
          except (KeyError, IndexError, ValueError) as e:
            errors.append(f'{label}: {e!r}')
            continue
          unknown = fivetools.unknown_tags(raw)
          if unknown:
            self.stderr.write(f"{label}: unknown tags shown as plain text: {', '.join(sorted(unknown))}")
          classes = fivetools.spell_classes(lookup, raw, books)
          if keep_classes:
            classes = [c for c in classes if c in keep_classes]
          if not classes:
            self.stderr.write(f'{label}: no classes')
          spells.append((raw['source'], fields, classes))
    if errors:
      raise CommandError('Nothing imported. Could not convert:\n  ' + '\n  '.join(errors))

    counts = {'created': 0, 'updated': 0, 'unchanged': 0}
    try:
      with transaction.atomic():
        for source_code, fields, classes in spells:
          counts[self.save_spell(source_code, fields, classes)] += 1
        if options['dry_run']:
          raise Rollback
    except Rollback:
      pass
    counts['skipped as reprinted'] = reprinted
    summary = ', '.join(f'{n} {what}' for what, n in counts.items())
    self.stdout.write(('Dry run, nothing saved: ' if options['dry_run'] else '') + summary)

  def save_spell(self, source_code, fields, classes):
    source, _ = SpellSource.objects.get_or_create(
      name=source_code.lower(),
      defaults={'full_name': fivetools.SOURCE_NAMES.get(source_code.upper(), '')})
    for name in classes:
      CasterClass.objects.get_or_create(name=name)

    spell = Spell.objects.filter(source=source, name=fields['name']).first()
    if spell is None:
      spell = Spell.objects.create(source=source, **fields)
      spell.classes.set(classes)
      return 'created'

    changed = [k for k, v in fields.items() if getattr(spell, k) != v]
    for k in changed:
      setattr(spell, k, fields[k])
    if changed:
      spell.save(update_fields=changed + ['updated'])
    old_classes = set(spell.classes.values_list('name', flat=True))
    if old_classes != set(classes):
      spell.classes.set(classes)
    return 'updated' if changed or old_classes != set(classes) else 'unchanged'
