# unidades/management/commands/actualizar_temperaturas.py
import itertools
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from unidades.models import Unidad
from pylogix import PLC 

CHUNK_SIZE = 20  # Cantidad de tags por lectura en lote

class Command(BaseCommand):
    help = 'Se conecta a PLCs Allen-Bradley usando pylogix para obtener valores de temperatura en lote.'

    def handle(self, *args, **options):
        now = timezone.now()

        # 1) Trae todas las Unidades y arma índices
        unidades = list(
            # Asegúrate de usar los nombres de campo correctos del modelo
            Unidad.objects.all().values('id', 'ip_plc', 'slot_plc', 'tag_plc')
        )
        if not unidades:
            self.stdout.write(self.style.WARNING("No hay Unidades (Cavidades) configuradas en la base de datos."))
            return

        # Índice: (ip, slot, tag) -> id de la unidad
        unidad_index = {(u['ip_plc'], u['slot_plc'], u['tag_plc']): u['id'] for u in unidades}

        # Ordenar para agrupar por PLC
        unidades_sorted = sorted(unidades, key=lambda x: (x['ip_plc'], x['slot_plc']))

        # Lista para guardar las Unidades que vamos a actualizar en bulk
        unidades_a_actualizar = [] 

        # 2) Recorre por (ip, slot)
        for (ip, slot), group_iter in itertools.groupby(unidades_sorted, key=lambda x: (x['ip_plc'], x['slot_plc'])):
            group = list(group_iter)
            tags = [g['tag_plc'] for g in group]

            self.stdout.write(f"\n🔌 Conectando a {ip} (slot {slot}) para leer {len(tags)} tags…")

            results_all = [] 
            
            # 2.1 Abrir conexión
            try:
                with PLC() as comm:
                    comm.IPAddress = ip
                    comm.ProcessorSlot = int(slot) if slot is not None else 0

                    # 3) Leer en chunks
                    for i in range(0, len(tags), CHUNK_SIZE):
                        chunk = tags[i:i + CHUNK_SIZE]
                        try:
                            res = comm.Read(chunk) 
                        except Exception as e:
                            self.stderr.write(f"❌ Error leyendo chunk {i//CHUNK_SIZE} en {ip}: {e}")
                            # Placeholder para error de lectura
                            res = [
                                type('Resp', (), {'TagName': t, 'Value': None, 'Status': 'Error'})()
                                for t in chunk
                            ]
                        
                        # Normalizar el resultado (pylogix puede devolver un objeto único o una lista)
                        if not isinstance(res, list):
                            res = [res]
                        results_all.extend(res)

            except Exception as e:
                self.stderr.write(f"❌ No fue posible establecer conexión a {ip}: {e}")
                # Si la conexión falla, marcamos todos los tags como error
                results_all = [
                    type('Resp', (), {'TagName': t, 'Value': None, 'Status': 'CommError'})()
                    for t in tags
                ]
            
            # 4) Procesar resultados y preparar actualizaciones
            for r in results_all:
                tag_name = getattr(r, 'TagName', None)
                status = getattr(r, 'Status', '')
                raw_value = getattr(r, 'Value', None)
                value_ok = raw_value if status == 'Success' else None

                # Buscar la unidad en la DB
                unidad_id = unidad_index.get((ip, slot, tag_name))
                if not unidad_id:
                    continue

                try:
                    unidad_obj = Unidad.objects.get(pk=unidad_id)
                except Unidad.DoesNotExist:
                    continue

                # Proceso de escalado y manejo de valor
                if value_ok is not None:
                    try:
                        # AJUSTAR ESCALADO AQUÍ: Si el PLC devuelve 45.2, usa float(value_ok).
                        # Si el PLC devuelve 452 y necesitas 45.2, usa: float(value_ok) / 10.0
                        temperatura_leida = float(value_ok)
                        
                        # 5) Actualizar el objeto
                        unidad_obj.temperatura_actual = temperatura_leida
                        unidad_obj.ultima_actualizacion = now
                        unidades_a_actualizar.append(unidad_obj)
                        
                        self.stdout.write(f"   ✅ {tag_name} → {temperatura_leida}°C ({status})")
                        
                    except (ValueError, TypeError) as e:
                        self.stderr.write(f"❌ Error de conversión para {tag_name}: {raw_value}. {e}")
                else:
                    self.stdout.write(f"   ⚠️ {tag_name} → NO LEÍDO ({status})")


        # 5) Actualizar en lote con transacción (una sola escritura a la DB)
        if unidades_a_actualizar:
            with transaction.atomic():
                Unidad.objects.bulk_update(
                    unidades_a_actualizar, 
                    ['temperatura_actual', 'ultima_actualizacion'],
                    batch_size=500
                )
            self.stdout.write(self.style.SUCCESS(f"✅ Actualizadas {len(unidades_a_actualizar)} unidades en total."))
        else:
            self.stdout.write(self.style.WARNING("⚠ No se actualizaron temperaturas válidas."))