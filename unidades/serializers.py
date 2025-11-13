# unidades/serializers.py
from rest_framework import serializers
from .models import Unidad

class UnidadSerializer(serializers.ModelSerializer):
    estado_temperatura = serializers.CharField(source='obtener_estado_temperatura', read_only=True)

    class Meta:
        model = Unidad
        fields = ['identificador', 'nombre', 'ip_plc', 'slot_plc', 'tag_plc', 
                  'temperatura_actual', 'ultima_actualizacion', 
                  'estado_temperatura']