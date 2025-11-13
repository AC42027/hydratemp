# unidades/models.py
from django.db import models
from django.utils import timezone

class Unidad(models.Model):
    # Identificación
    identificador = models.IntegerField(
        unique=True,
        verbose_name="Número de Unidad/Cavidad"
    )
    nombre = models.CharField(
        max_length=50,
        verbose_name="Nombre de la Unidad"
    )
    
    # Parámetros del PLC (Para pylogix)
    ip_plc = models.CharField(
        max_length=15,
        verbose_name="IP del PLC asociado"
    )
    slot_plc = models.IntegerField(
        default=0,
        verbose_name="Slot del Procesador (PLC)"
    )
    tag_plc = models.CharField(
        max_length=100,
        verbose_name="Tag o Dirección del PLC"
    )
    
    # Valores de monitoreo
    temperatura_actual = models.FloatField(
        default=25.0,
        verbose_name="Temperatura Actual (°C)"
    )

    ultima_actualizacion = models.DateTimeField(
        default=timezone.now,
        verbose_name="Última Actualización"
    )

    def __str__(self):
        return f"{self.nombre} ({self.ip_plc})"
        
    def obtener_estado_temperatura(self):
        """ Determina el color (estado) según la temperatura. """
        temp = self.temperatura_actual
        if temp <= 40.0: return 'verde' 
        elif temp > 40.0 and temp <= 55.0: return 'amarillo'
        return 'rojo' 

    class Meta:
        verbose_name = "Unidad Hidráulica"
        verbose_name_plural = "Unidades Hidráulicas"
        ordering = ['identificador']