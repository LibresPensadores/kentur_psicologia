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
    context = {
        'usuario': request.user,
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