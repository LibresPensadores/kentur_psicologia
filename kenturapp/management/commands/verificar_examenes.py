"""
Script para verificar exámenes sin preguntas y agregarles preguntas de un banco.
Uso: python manage.py verificar_examenes [opciones]
"""

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count, Q
from kenturapp.models import Examen, BancoDocente, PreguntaExamen, ExamenPreguntaBanco, OpcionRespuesta
from django.db.models import Max


class Command(BaseCommand):
    help = 'Verifica exámenes sin preguntas y les agrega preguntas de un banco disponible'

    def add_arguments(self, parser):
        parser.add_argument(
            '--auto-fix',
            action='store_true',
            help='Agrega automáticamente preguntas de bancos a exámenes sin preguntas',
        )
        
        parser.add_argument(
            '--examen-id',
            type=int,
            help='ID específico del examen a verificar',
        )
        
        parser.add_argument(
            '--banco-id',
            type=int,
            help='ID específico del banco a usar',
        )
        
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Mostrar información detallada de todos los exámenes',
        )

    def handle(self, *args, **options):
        auto_fix = options.get('auto_fix', False)
        examen_id = options.get('examen_id')
        banco_id = options.get('banco_id')
        verbose = options.get('verbose', False)

        # Construir query base
        query = Examen.objects.all()
        if examen_id:
            query = query.filter(id=examen_id)

        # Procesar exámenes
        examenes_sin_preguntas = []
        examenes_con_preguntas = []
        
        for examen in query:
            total_preguntas_directas = examen.preguntas.count()
            total_preguntas_banco = examen.preguntas_banco.count()
            total_preguntas = total_preguntas_directas + total_preguntas_banco
            
            if total_preguntas == 0:
                examenes_sin_preguntas.append({
                    'examen': examen,
                    'preguntas_directas': total_preguntas_directas,
                    'preguntas_banco': total_preguntas_banco,
                })
            else:
                examenes_con_preguntas.append({
                    'examen': examen,
                    'preguntas_directas': total_preguntas_directas,
                    'preguntas_banco': total_preguntas_banco,
                    'total': total_preguntas,
                })

        # Mostrar resumen
        self.stdout.write(self.style.HTTP_INFO(f'\n' + '═' * 90))
        self.stdout.write(self.style.HTTP_INFO(f'  📊 REPORTE DE EXÁMENES'))
        self.stdout.write(self.style.HTTP_INFO(f'═' * 90))
        
        self.stdout.write(self.style.SUCCESS(f'✅ Total de exámenes: {query.count()}'))
        self.stdout.write(self.style.SUCCESS(f'✅ Exámenes CON preguntas: {len(examenes_con_preguntas)}'))
        self.stdout.write(self.style.WARNING(f'❌ Exámenes SIN preguntas: {len(examenes_sin_preguntas)}'))

        # Mostrar exámenes con preguntas si verbose
        if verbose and examenes_con_preguntas:
            self.stdout.write(self.style.HTTP_INFO(f'\n📝 EXÁMENES CON PREGUNTAS:'))
            self.stdout.write(self.style.HTTP_INFO(f'─' * 90))
            
            for item in examenes_con_preguntas:
                examen = item['examen']
                self.stdout.write(
                    f'✅ [ID: {examen.id}] {examen.titulo}\n'
                    f'   Docente: {examen.creado_por.nombres} {examen.creado_por.apellidos}\n'
                    f'   Curso: {examen.curso.nombre}\n'
                    f'   Preguntas Directas: {item["preguntas_directas"]} | Banco: {item["preguntas_banco"]} | Total: {item["total"]}\n'
                    f'   Estado: {examen.get_estado_display()}\n'
                )

        # Mostrar exámenes sin preguntas
        if examenes_sin_preguntas:
            self.stdout.write(self.style.HTTP_INFO(f'\n❌ EXÁMENES SIN PREGUNTAS:'))
            self.stdout.write(self.style.HTTP_INFO(f'─' * 90))
            
            for idx, item in enumerate(examenes_sin_preguntas, 1):
                examen = item['examen']
                self.stdout.write(
                    f'{idx}. [ID: {examen.id}] {examen.titulo}\n'
                    f'   Docente: {examen.creado_por.nombres} {examen.creado_por.apellidos}\n'
                    f'   Curso: {examen.curso.nombre}\n'
                    f'   Estado: {examen.get_estado_display()}\n'
                    f'   Tipo: {examen.get_tipo_examen_display()}\n'
                )

            self.stdout.write(self.style.HTTP_INFO(f'─' * 90))

            # Si no es auto-fix, solo mostrar
            if not auto_fix:
                self.stdout.write(self.style.WARNING(
                    '\n💡 Para agregar preguntas automáticamente, ejecuta:\n'
                    '   python manage.py verificar_examenes --auto-fix\n'
                ))
                return

            # Auto-fix: agregar preguntas
            self.stdout.write(self.style.HTTP_INFO('\n🔧 AGREGANDO PREGUNTAS...\n'))

            for item in examenes_sin_preguntas:
                examen = item['examen']
                
                # Obtener banco disponible
                if banco_id:
                    banco = BancoDocente.objects.filter(id=banco_id, docente=examen.creado_por).first()
                else:
                    # Buscar el primer banco del mismo docente
                    banco = BancoDocente.objects.filter(
                        docente=examen.creado_por,
                        activo=True
                    ).order_by('-fecha_creacion').first()

                if not banco:
                    self.stdout.write(
                        self.style.WARNING(
                            f'⚠️  [{examen.id}] {examen.titulo}\n'
                            f'   No hay bancos disponibles para el docente {examen.creado_por.nombres}'
                        )
                    )
                    continue

                # Obtener preguntas del banco
                preguntas_banco = banco.preguntas.all()
                
                if not preguntas_banco.exists():
                    self.stdout.write(
                        self.style.WARNING(
                            f'⚠️  [{examen.id}] {examen.titulo}\n'
                            f'   El banco "{banco.nombre}" no tiene preguntas'
                        )
                    )
                    continue

                # Agregar preguntas del banco
                ultima_orden = max(
                    examen.preguntas.aggregate(Max('orden'))['orden__max'] or 0,
                    examen.preguntas_banco.aggregate(Max('orden'))['orden__max'] or 0
                )

                preguntas_agregadas = 0
                
                for i, pregunta in enumerate(preguntas_banco, start=1):
                    nueva_orden = ultima_orden + i

                    try:
                        # Crear en ExamenPreguntaBanco
                        epb, created_epb = ExamenPreguntaBanco.objects.get_or_create(
                            examen=examen,
                            pregunta_banco=pregunta,
                            defaults={
                                'orden': nueva_orden,
                                'puntaje_asignado': pregunta.puntaje_sugerido or 1.0
                            }
                        )

                        # Crear PreguntaExamen
                        pregunta_examen, created_examen = PreguntaExamen.objects.get_or_create(
                            examen=examen,
                            orden=nueva_orden,
                            pregunta_banco=pregunta,
                            defaults={
                                'titulo': pregunta.titulo,
                                'descripcion': pregunta.descripcion,
                                'tipo_pregunta': pregunta.tipo_pregunta,
                                'puntaje': pregunta.puntaje_sugerido or 1.0,
                                'es_del_banco': True,
                            }
                        )

                        # Copiar opciones si es tipo selección
                        if pregunta.tipo_pregunta in ['seleccion_simple', 'seleccion_extendida'] and created_examen:
                            opciones_banco = pregunta.opciones_seleccion.all()
                            for opcion_banco in opciones_banco:
                                OpcionRespuesta.objects.get_or_create(
                                    pregunta=pregunta_examen,
                                    orden=opcion_banco.orden,
                                    defaults={
                                        'texto': opcion_banco.texto,
                                        'es_correcta': opcion_banco.es_correcta,
                                    }
                                )

                        if created_epb or created_examen:
                            preguntas_agregadas += 1

                    except Exception as e:
                        self.stdout.write(
                            self.style.ERROR(
                                f'   ❌ Error al agregar pregunta: {str(e)}'
                            )
                        )

                # Recalcular puntaje total
                try:
                    examen.calcular_puntaje_total()
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f'   ⚠️  Error al calcular puntaje: {str(e)}'))

                if preguntas_agregadas > 0:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'✅ [{examen.id}] {examen.titulo}\n'
                            f'   ✓ {preguntas_agregadas} preguntas agregadas del banco "{banco.nombre}"'
                        )
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING(
                            f'⚠️  [{examen.id}] {examen.titulo}\n'
                            f'   Las preguntas ya estaban agregadas'
                        )
                    )

        self.stdout.write(self.style.SUCCESS(f'\n✅ Proceso completado.\n'))
        self.stdout.write(self.style.HTTP_INFO(f'═' * 90 + '\n'))
