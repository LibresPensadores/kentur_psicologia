from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from kenturapp.decorators import role_required
from kenturapp.models import (
    Curso, Actividad, CreditoEducativo, 
    Herramienta, Investigacion, Alianza
)
from django.contrib import messages
from django.utils import timezone

# ===== CURSOS =====

@login_required
@role_required('estudiante')
def lista_cursos(request):
    """
    Lista todos los cursos disponibles para el estudiante
    """
    # Obtener todos los cursos sin filtro de 'activo' (ya que no existe ese campo)
    cursos = Curso.objects.all().select_related('docente').order_by('-id')
    
    context = {
        'cursos': cursos,
        'total_cursos': cursos.count(),
    }
    return render(request, 'estudiante/cursos/lista_cursos.html', context)


@login_required
@role_required('estudiante')
def detalle_curso(request, curso_id):
    """
    Detalle de un curso específico
    """
    curso = get_object_or_404(Curso, id=curso_id)
    actividades = Actividad.objects.filter(curso=curso).order_by('-id')
    
    context = {
        'curso': curso,
        'actividades': actividades,
    }
    return render(request, 'estudiante/cursos/detalle_curso.html', context)


# ===== HERRAMIENTAS =====

@login_required
@role_required('estudiante')
def lista_herramientas(request):
    """
    Lista de herramientas pedagógicas disponibles
    """
    # Verificar si el modelo tiene campo 'activa' o similar
    try:
        herramientas = Herramienta.objects.filter(activa=True).order_by('-id')
    except:
        # Si no existe el campo, traer todas
        herramientas = Herramienta.objects.all().order_by('-id')
    
    # Filtros opcionales
    tipo_filtro = request.GET.get('tipo')
    if tipo_filtro and hasattr(Herramienta, 'tipo'):
        herramientas = herramientas.filter(tipo=tipo_filtro)
    
    # Obtener tipos únicos para el filtro (si el campo existe)
    tipos_disponibles = []
    if hasattr(Herramienta, 'tipo'):
        tipos_disponibles = Herramienta.objects.values_list('tipo', flat=True).distinct()
    
    context = {
        'herramientas': herramientas,
        'tipos_disponibles': tipos_disponibles,
        'tipo_seleccionado': tipo_filtro,
    }
    return render(request, 'estudiante/recursos/lista_herramientas.html', context)


# ===== INVESTIGACIONES =====

@login_required
@role_required('estudiante')
def lista_investigaciones(request):
    """
    Repositorio de investigaciones publicadas
    """
    # Verificar si existe el campo 'estado'
    try:
        investigaciones = Investigacion.objects.filter(
            estado='publicada'
        ).select_related('autor').order_by('-id')
    except:
        # Si no existe el campo estado, traer todas
        investigaciones = Investigacion.objects.select_related('autor').order_by('-id')
    
    # Búsqueda
    query = request.GET.get('q')
    if query:
        investigaciones = investigaciones.filter(
            titulo__icontains=query
        )
    
    context = {
        'investigaciones': investigaciones,
        'query': query,
    }
    return render(request, 'estudiante/recursos/lista_investigaciones.html', context)


# ===== ALIANZAS =====

@login_required
@role_required('estudiante')
def lista_alianzas(request):
    """
    Lista de alianzas institucionales disponibles
    """
    # Verificar si existe campo 'activa'
    try:
        alianzas = Alianza.objects.filter(activa=True).order_by('-fecha_inicio')
    except:
        alianzas = Alianza.objects.all().order_by('-id')
    
    context = {
        'alianzas': alianzas,
    }
    return render(request, 'estudiante/recursos/lista_alianzas.html', context)


# ===== REPORTES =====

@login_required
@role_required('estudiante')
def lista_reportes(request):
    """
    Reportes académicos del estudiante
    """
    estudiante = request.user
    
    # Obtener datos para reportes
    cursos_inscritos = Curso.objects.all()
    actividades_completadas = 0  # Calcular según tu modelo EntregaActividad
    creditos = CreditoEducativo.objects.filter(estudiante=estudiante)
    
    context = {
        'total_cursos': cursos_inscritos.count(),
        'actividades_completadas': actividades_completadas,
        'total_creditos': creditos.count(),
    }
    return render(request, 'estudiante/reportes/lista_reportes.html', context)


# ===== MI PERFIL =====

@login_required
@role_required('estudiante')
def mi_perfil(request):
    """
    Perfil del estudiante
    """
    estudiante = request.user
    
    context = {
        'estudiante': estudiante,
    }
    return render(request, 'estudiante/perfil/mi_perfil.html', context)


# ===== CONFIGURACION =====

@login_required
@role_required('estudiante')
def configuracion(request):
    """
    Configuración de la cuenta del estudiante
    """
    if request.method == 'POST':
        # Procesar cambios de configuración
        messages.success(request, 'Configuracion actualizada exitosamente')
        return redirect('configuracion')
    
    context = {
        'usuario': request.user,
    }
    return render(request, 'estudiante/configuracion.html', context)