# unidades/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.panel_monitoreo, name='panel_monitoreo'),
    path('api/unidades/', views.UnidadListAPIView.as_view(), name='api_unidades_list'),
]