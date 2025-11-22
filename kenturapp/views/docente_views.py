from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from kenturapp.decorators import role_required
from kenturapp.models import Curso, CustomUser
from django.db.models import Count
import random
import string

# ===== GESTIÓN DE CURSOS PARA DOCENTES =====

@login_required
@role_required('docente')
def mis_cursos(request):
    """Lista todos los cursos del docente"""
    # Obtener cursos del docente actual
    cursos = Curso.objects.filter(docente=request.user).order_by('-fecha_creacion')
    
    # Estadísticas
    total_cursos = cursos.count()
    cursos_activos = cursos.filter(activo=True).count()
    
    # Calcular total de estudiantes (si hay inscripciones)
    total_estudiantes = 0  # Por ahora, hasta que implementes inscripciones
    
    # Obtener opciones de nivel para el formulario
    niveles = Curso.NIVEL_CHOICES
    
    context = {
        'cursos': cursos,
        'total_cursos': total_cursos,
        'cursos_activos': cursos_activos,
        'total_estudiantes': total_estudiantes,
        'niveles': niveles,  # Para el modal
    }
    
    return render(request, 'docentes/mis_cursos.html', context)


@login_required
@role_required('docente')
def crear_curso(request):
    """Crear un nuevo curso"""
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        codigo = request.POST.get('codigo', '').strip().upper()
        descripcion = request.POST.get('descripcion', '').strip()
        creditos = request.POST.get('creditos', 3)
        horas_semanales = request.POST.get('horas_semanales', 4)
        nivel = request.POST.get('nivel', 'basico')
        
        # Validaciones
        if not nombre or not codigo:
            messages.error(request, 'El nombre y código del curso son obligatorios.')
            return redirect('mis_cursos')
        
        # Verificar que el código no exista
        if Curso.objects.filter(codigo=codigo).exists():
            messages.error(request, f'Ya existe un curso con el código {codigo}.')
            return redirect('mis_cursos')
        
        # Validar créditos y horas
        try:
            creditos = int(creditos)
            horas_semanales = int(horas_semanales)
            
            if creditos < 1 or creditos > 10:
                messages.error(request, 'Los créditos deben estar entre 1 y 10.')
                return redirect('mis_cursos')
                
            if horas_semanales < 1 or horas_semanales > 20:
                messages.error(request, 'Las horas semanales deben estar entre 1 y 20.')
                return redirect('mis_cursos')
                
        except ValueError:
            messages.error(request, 'Créditos y horas semanales deben ser números válidos.')
            return redirect('mis_cursos')
        
        # Validar nivel
        valid_levels = [choice[0] for choice in Curso.NIVEL_CHOICES]
        if nivel not in valid_levels:
            messages.error(request, 'Nivel seleccionado no válido.')
            return redirect('mis_cursos')
        
        try:
            # Crear el curso
            curso = Curso.objects.create(
                nombre=nombre.title(),
                codigo=codigo,
                descripcion=descripcion,
                creditos=creditos,
                horas_semanales=horas_semanales,
                nivel=nivel,
                docente=request.user,
                activo=True
            )
            
            messages.success(
                request, 
                f'Curso "{curso.nombre}" ({curso.codigo}) creado exitosamente.'
            )
            
        except Exception as e:
            messages.error(request, f'Error al crear el curso: {str(e)}')
        
        return redirect('mis_cursos')
    
    # Si es GET, redirigir a mis cursos
    return redirect('mis_cursos')


@login_required
@role_required('docente')
def editar_curso(request, curso_id):
    """Editar un curso existente"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        codigo = request.POST.get('codigo', '').strip().upper()
        descripcion = request.POST.get('descripcion', '').strip()
        creditos = request.POST.get('creditos', 3)
        horas_semanales = request.POST.get('horas_semanales', 4)
        nivel = request.POST.get('nivel', 'basico')
        
        # Validaciones
        if not nombre or not codigo:
            messages.error(request, 'El nombre y código del curso son obligatorios.')
            return redirect('mis_cursos')
        
        # Verificar que el código no exista (excepto el actual)
        if Curso.objects.filter(codigo=codigo).exclude(id=curso_id).exists():
            messages.error(request, f'Ya existe otro curso con el código {codigo}.')
            return redirect('mis_cursos')
        
        # Validar créditos y horas
        try:
            creditos = int(creditos)
            horas_semanales = int(horas_semanales)
            
            if creditos < 1 or creditos > 10:
                messages.error(request, 'Los créditos deben estar entre 1 y 10.')
                return redirect('mis_cursos')
                
            if horas_semanales < 1 or horas_semanales > 20:
                messages.error(request, 'Las horas semanales deben estar entre 1 y 20.')
                return redirect('mis_cursos')
                
        except ValueError:
            messages.error(request, 'Créditos y horas semanales deben ser números válidos.')
            return redirect('mis_cursos')
        
        # Validar nivel
        valid_levels = [choice[0] for choice in Curso.NIVEL_CHOICES]
        if nivel not in valid_levels:
            messages.error(request, 'Nivel seleccionado no válido.')
            return redirect('mis_cursos')
        
        try:
            # Actualizar el curso
            curso.nombre = nombre.title()
            curso.codigo = codigo
            curso.descripcion = descripcion
            curso.creditos = creditos
            curso.horas_semanales = horas_semanales
            curso.nivel = nivel
            curso.save()
            
            messages.success(
                request, 
                f'Curso "{curso.nombre}" actualizado exitosamente.'
            )
            
        except Exception as e:
            messages.error(request, f'Error al actualizar el curso: {str(e)}')
        
        return redirect('mis_cursos')
    
    # Si es GET, redirigir a mis cursos
    return redirect('mis_cursos')


@login_required
@role_required('docente')
def detalle_curso_docente(request, curso_id):
    """Ver detalles de un curso específico"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    
    # Estadísticas del curso
    # total_estudiantes = curso.inscripciones.count()  # Cuando implementes inscripciones
    total_estudiantes = 0  # Por ahora
    
    context = {
        'curso': curso,
        'total_estudiantes': total_estudiantes,
    }
    
    return render(request, 'docentes/detalle_curso.html', context)


@login_required
@role_required('docente')
def toggle_curso(request, curso_id):
    """Activar/Desactivar un curso"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    
    # Cambiar estado
    curso.activo = not curso.activo
    curso.save()
    
    estado = "activado" if curso.activo else "desactivado"
    messages.success(request, f'Curso "{curso.nombre}" {estado} exitosamente.')
    
    return redirect('mis_cursos')


@login_required
@role_required('docente')
def eliminar_curso(request, curso_id):
    """Eliminar un curso (con confirmación)"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    
    if request.method == 'POST':
        nombre_curso = curso.nombre
        # Soft delete - mantener datos históricos
        curso.activo = False
        curso.save()
        messages.success(request, f'Curso "{nombre_curso}" eliminado exitosamente.')
        return redirect('mis_cursos')
    
    # Si es GET, mostrar página de confirmación
    context = {
        'curso': curso,
    }
    return render(request, 'docentes/confirmar_eliminar_curso.html', context)


# ===== UTILIDADES =====

def generar_codigo_curso():
    """Generar un código único para el curso"""
    while True:
        codigo = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        if not Curso.objects.filter(codigo=codigo).exists():
            return codigo


# ===== VISTA AJAX PARA VERIFICAR CÓDIGO =====

@login_required
@role_required('docente')
def verificar_codigo_curso(request):
    """Verificar si un código de curso ya existe (AJAX)"""
    if request.method == 'GET':
        codigo = request.GET.get('codigo', '').strip().upper()
        curso_id = request.GET.get('curso_id', None)
        
        if not codigo:
            return JsonResponse({'exists': False, 'message': 'Código vacío'})
        
        # Verificar existencia (excluir el curso actual si se está editando)
        query = Curso.objects.filter(codigo=codigo)
        if curso_id:
            query = query.exclude(id=curso_id)
        
        exists = query.exists()
        
        return JsonResponse({
            'exists': exists,
            'message': f'El código {codigo} ya está en uso' if exists else f'Código {codigo} disponible'
        })
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)