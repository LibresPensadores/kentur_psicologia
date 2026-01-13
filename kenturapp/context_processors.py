"""
Context processors para proporcionar datos globales a las templates
"""
from django.utils import timezone
from kenturapp.models import Inscripcion, Actividad


def cursos_inscritos(request):
    """
    Proporciona los cursos inscritos del usuario a todas las templates
    Disponible como {{ cursos_inscritos_navbar }}
    """
    cursos = []
    
    if request.user.is_authenticated and hasattr(request.user, 'rol') and request.user.rol == 'estudiante':
        try:
            inscripciones = Inscripcion.objects.filter(
                estudiante=request.user,
                estado__in=['activa', 'completada', 'aprobada']
            ).select_related('curso', 'curso__docente').order_by('-fecha_inscripcion')[:8]
            
            cursos = [
                {
                    'id': insc.curso.id,
                    'nombre': insc.curso.nombre,
                    'codigo': insc.curso.codigo,
                    'docente': insc.curso.docente.get_full_name() if insc.curso.docente else 'Sin asignar',
                    'estado': insc.estado,
                }
                for insc in inscripciones
            ]
        except Exception as e:
            print(f"Error en context processor cursos_inscritos: {e}")
    
    return {
        'cursos_inscritos_navbar': cursos,
    }


def actividades_urgentes(request):
    """
    Proporciona las actividades urgentes del usuario (próximas a vencer)
    Disponible como {{ actividades_urgentes_navbar }}
    """
    actividades = []
    
    if request.user.is_authenticated and hasattr(request.user, 'rol') and request.user.rol == 'estudiante':
        try:
            from kenturapp.models import Curso
            
            inscripciones = Inscripcion.objects.filter(
                estudiante=request.user,
                estado__in=['activa', 'completada', 'aprobada']
            ).values_list('curso', flat=True)
            
            cursos_inscritos = Curso.objects.filter(id__in=inscripciones)
            
            actividades_query = Actividad.objects.filter(
                curso__in=cursos_inscritos,
                activa=True
            ).select_related('curso').order_by('fecha_entrega')[:3]
            
            for actividad in actividades_query:
                try:
                    if hasattr(actividad, 'fecha_entrega') and actividad.fecha_entrega:
                        dias_restantes = (actividad.fecha_entrega - timezone.now().date()).days
                        actividades.append({
                            'id': actividad.id,
                            'titulo': actividad.titulo,
                            'curso': actividad.curso.nombre,
                            'fecha_entrega': actividad.fecha_entrega,
                            'dias_restantes': dias_restantes,
                            'urgente': dias_restantes <= 2 and dias_restantes >= 0,
                        })
                except (TypeError, AttributeError):
                    pass
        except Exception as e:
            print(f"Error en context processor actividades_urgentes: {e}")
    
    return {
        'actividades_urgentes_navbar': actividades,
    }
