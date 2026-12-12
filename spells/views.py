from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse

from dndspells.editions import EDITIONS

from .models import *

def app_config():
  """What the frontend needs to know about this edition's app (see js/src/config.js)."""
  order = settings.SOURCE_ORDER
  sources = sorted(SpellSource.objects.values_list('name', flat=True),
                   key=lambda s: (order.index(s) if s in order else len(order), s))
  return {
    'edition': settings.EDITION,
    'apiBase': reverse('api-root'),
    'adminBase': reverse('admin:index'),
    'csrfCookieName': settings.CSRF_COOKIE_NAME,
    'classes': list(CasterClass.objects.order_by('name').values()),
    'sources': sources,
    'defaultSources': settings.DEFAULT_SOURCES,
    # None when caching is off: the frontend then asks for the unversioned list.
    'dataVersion': data_version() if settings.CACHE_SPELL_LIST else None,
    # For the edition switcher, which is hidden unless there are two.
    'editions': [{'slug': slug, 'label': EDITIONS[slug]['label'], 'path': EDITIONS[slug]['path']}
                 for slug in settings.ACTIVE_EDITIONS],
  }

def index(request):
  response = render(request, 'index.html', {'app_config': app_config()})
  # The web server sends a visitor who comes back to / to the edition they
  # used last (see the README's nginx example).
  response.set_cookie('edition', settings.EDITION, max_age=365 * 24 * 60 * 60, path='/',
                      secure=settings.SESSION_COOKIE_SECURE, samesite='Lax')
  return response

def whoami(request):
  """Whether the visitor is logged in, and so may edit spells."""
  return JsonResponse({'authenticated': request.user.is_authenticated})
