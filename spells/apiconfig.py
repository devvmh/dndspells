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
