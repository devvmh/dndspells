from django.conf import settings
from django.utils.cache import patch_cache_control
from rest_framework.permissions import SAFE_METHODS
from rest_framework.serializers import *
from rest_framework.viewsets import *
from .models import *

class SpellSerializer(ModelSerializer):
  class Meta:
    model = Spell
    fields = ('id', 'name', 'level', 'school', 'ritual', 'concentration',
              'classes', 'casting_time', 'range', 'components', 'duration',
              'description', 'source')

class SpellViewSet(ModelViewSet):
  queryset = Spell.objects.prefetch_related('classes')
  serializer_class = SpellSerializer
  filterset_fields = ('id', 'name', 'level', 'school', 'ritual',
                      'concentration', 'classes', 'casting_time', 'range',
                      'components', 'duration', 'description', 'source')

  def perform_authentication(self, request):
    # Anyone may read, so reads don't look up the session. Looking it up adds
    # "Vary: Cookie", and the cookies change as visitors switch editions,
    # which would keep browsers from reusing the cached spell list.
    if request.method not in SAFE_METHODS:
      super().perform_authentication(request)

  def list(self, request, *args, **kwargs):
    response = super().list(request, *args, **kwargs)
    # The page asks for spells.json?v=<data_version()>, so a new version is a
    # new URL and the browser can keep this one.
    if settings.CACHE_SPELL_LIST and 'v' in request.query_params:
      patch_cache_control(response, public=True, max_age=365 * 24 * 60 * 60, immutable=True)
    return response
