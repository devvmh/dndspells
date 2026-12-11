# Passenger entry point. Passenger's passenger_python setting picks the
# virtualenv; this only puts the project root on the path.
import os, sys

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PROJECT_DIR)
sys.path.insert(0, PROJECT_DIR)

os.environ['DJANGO_SETTINGS_MODULE'] = 'dndspells.settings'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
