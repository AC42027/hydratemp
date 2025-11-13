# unidades/views.py
from django.shortcuts import render
from .models import Unidad
from rest_framework import generics
from .serializers import UnidadSerializer

# Vista para el Panel HTML (el dashboard principal)
def panel_monitoreo(request):
    unidades = Unidad.objects.all()
    context = {'unidades': unidades}
    return render(request, 'unidades/panel.html', context) 


# Vista para la API (usada por tu frontend)
class UnidadListAPIView(generics.ListAPIView):
    queryset = Unidad.objects.all()
    serializer_class = UnidadSerializer