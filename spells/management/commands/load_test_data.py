from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from spells.models import Spell
from spells.tests.base import load_fixture


class Command(BaseCommand):
  help = ('Fill an empty database with the test fixture spells, and optionally '
          'a superuser. For end-to-end tests; never run it against real data.')

  def add_arguments(self, parser):
    parser.add_argument('--admin-password',
                        help='Also create a superuser "admin" with this password.')

  def handle(self, *args, **options):
    if Spell.objects.exists():
      raise CommandError('The database already has spells; refusing to add test data.')
    load_fixture()
    if options['admin_password']:
      User.objects.create_superuser('admin', 'admin@example.com', options['admin_password'])
    self.stdout.write(f'Loaded {Spell.objects.count()} test spells.')
