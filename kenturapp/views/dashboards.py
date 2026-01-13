from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from kenturapp.decorators import role_required
from kenturapp.models import Curso, Actividad, CustomUser
from django.utils import timezone
from datetime import timedelta

# ===== DASHBOARD ADMIN =====

def dashboard_admin(request):
    """Dashboard principal para administradores"""
    context = {
        'total_usuarios': CustomUser.objects.count(),
        'total_cursos': Curso.objects.count(),
    }
    return render(request, 'dashboards/admin_dashboard.html', context)


# ===== DASHBOARD DOCENTE =====
@login_required
@role_required('docente')
def dashboard_docente(request):
    """Dashboard para docentes con estadísticas y contenido personalizado."""
    
    # Obtener cursos del docente
    cursos = Curso.objects.filter(docente=request.user)
    cursos_activos = cursos.filter(activo=True)
    cursos_recientes = cursos.order_by('-fecha_creacion')[:3]
    
    # Obtener actividades recientes
    actividades_recientes = Actividad.objects.filter(
        curso__docente=request.user
    ).order_by('-fecha_creacion')[:5]
    
    # Calcular estadísticas
    total_cursos = cursos.count()
    total_cursos_activos = cursos_activos.count()
    total_estudiantes = 0  # TODO: Implementar cuando tengamos el modelo de inscripciones
    total_actividades = Actividad.objects.filter(curso__docente=request.user).count()
    
    context = {
        'total_cursos': total_cursos,
        'total_cursos_activos': total_cursos_activos,
        'total_estudiantes': total_estudiantes,
        'total_actividades': total_actividades,
        'cursos_recientes': cursos_recientes,
        'tareas_pendientes': [],  # TODO: Implementar sistema de tareas
        'actividades_recientes': actividades_recientes,
    }
    
    return render(request, 'dashboards/docente_dashboard.html', context)
# ===== DASHBOARD ESTUDIANTE =====
@login_required
@role_required('estudiante')
def dashboard_estudiante(request):
    """Dashboard principal para estudiantes"""
    from kenturapp.models import Inscripcion, Curso, Actividad, CreditoEducativo
    
    # Obtener cursos inscritos
    inscripciones = Inscripcion.objects.filter(
        estudiante=request.user,
        estado__in=['activa', 'completada', 'aprobada']
    ).select_related('curso', 'curso__docente').order_by('-fecha_inscripcion')
    
    cursos_inscritos = [insc.curso for insc in inscripciones]
    
    # Obtener actividades pendientes de los cursos inscritos
    actividades_pendientes = Actividad.objects.filter(
        curso__in=cursos_inscritos,
        activa=True
    ).select_related('curso').order_by('fecha_entrega')
    
    # Agregar información de días restantes para cada actividad (manejo seguro de tipos)
    for actividad in actividades_pendientes:
        try:
            if hasattr(actividad, 'fecha_entrega') and actividad.fecha_entrega:
                dias_restantes = (actividad.fecha_entrega - timezone.now().date()).days
                actividad.dias_restantes = max(0, dias_restantes)
            else:
                actividad.dias_restantes = None
        except (TypeError, AttributeError):
            actividad.dias_restantes = None
    
    # Obtener créditos educativos
    creditos = CreditoEducativo.objects.filter(
        usuario=request.user
    ).order_by('-fecha_solicitud')
    
    creditos_activos = creditos.filter(
        estado__in=['aprobado', 'en_pago', 'desembolsado']
    ).count()
    
    # Notificaciones (placeholder)
    notificaciones = []
    
    # Estadísticas
    stats = {
        'total_cursos_inscritos': len(cursos_inscritos),
        'actividades_pendientes': actividades_pendientes.count(),
        'creditos_activos': creditos_activos,
        'progreso_general': 65,  # Placeholder - calcular según actividades completadas
    }
    
    context = {
        'usuario': request.user,
        'cursos_inscritos': cursos_inscritos,
        'actividades_pendientes': actividades_pendientes[:5],
        'creditos_educativos': creditos[:3],
        'notificaciones': notificaciones,
        'stats': stats,
    }
    return render(request, 'dashboards/estudiante_dashboard.html', context)


# ===== DASHBOARD ALIADO =====
@login_required
@role_required('aliado')
def dashboard_aliado(request):
    """Dashboard principal para aliados"""
    context = {
        'usuario': request.user,
    }
    return render(request, 'dashboards/aliado_dashboard.html', context)


# ===== DASHBOARD CLIENTE CREDITO =====
@login_required
@role_required('cliente')
def dashboard_cliente_credito(request):
    """Dashboard principal para clientes de credito"""
    context = {
        'usuario': request.user,
    }
    return render(request, 'dashboards/dashboard_cliente_credito.html', context)