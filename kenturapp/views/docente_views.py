from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, FileResponse, Http404
from kenturapp.decorators import role_required
from kenturapp.models import Curso, CustomUser, Actividad, EntregaActividad, Examen, Inscripcion, MaterialDidactico, AsignacionCurso, CodigoInscripcion, BancoPreguntas, OpcionBancoPreguntas, ParejaEmparejarBanco, SelectorPalabrasBanco, BancoDocente, ExamenPreguntaBanco, PreguntaExamen, OpcionRespuesta
from django.db.models import Count, Avg, Max
from django.utils import timezone
import random
import string
import os
import json
from datetime import datetime, timedelta

# ===== GESTIÓN DE CURSOS PARA DOCENTES =====

@login_required
@role_required('docente')
def mis_cursos(request):
    """Lista todos los cursos del docente"""
    cursos = Curso.objects.filter(docente=request.user).order_by('-fecha_creacion')
    
    total_cursos = cursos.count()
    cursos_activos = cursos.filter(activo=True).count()
    total_estudiantes = Inscripcion.objects.filter(
        curso__docente=request.user,
        estado='activa'
    ).count()
    
    context = {
        'cursos': cursos,
        'total_cursos': total_cursos,
        'cursos_activos': cursos_activos,
        'total_estudiantes': total_estudiantes,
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
    
    inscripciones = curso.inscripciones.filter(estado='activa')
    actividades = curso.actividades.filter(activa=True).order_by('fecha_entrega')
    examenes = curso.examenes.all().order_by('-fecha_creacion')
    
    total_estudiantes = inscripciones.count()
    total_actividades = actividades.count()
    
    context = {
        'curso': curso,
        'inscripciones': inscripciones,
        'actividades': actividades,
        'examenes': examenes,
        'total_estudiantes': total_estudiantes,
        'total_actividades': total_actividades,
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


# ===== GESTIÓN DE ACTIVIDADES =====

@login_required
@role_required('docente')
def actividades_docente(request):
    """Vista general de todas las actividades del docente"""
    # Obtener cursos
    cursos = Curso.objects.filter(docente=request.user, activo=True)
    
    # Obtener todas las actividades
    actividades = Actividad.objects.filter(
        curso__docente=request.user,
        activa=True
    ).select_related('curso').order_by('fecha_entrega')
    
    # Filtro por curso
    curso_id = request.GET.get('curso')
    if curso_id:
        actividades = actividades.filter(curso_id=curso_id)
        
    context = {
        'actividades': actividades,
        'cursos': cursos,
        'curso_seleccionado': int(curso_id) if curso_id else None,
        'total_actividades': actividades.count(),
        'actividades_pendientes': actividades.filter(fecha_entrega__gte=timezone.now().date()).count()
    }
    return render(request, 'docentes/todas_actividades.html', context)


@login_required
@role_required('docente')
def actividades_curso(request, curso_id):
    """Ver y gestionar actividades de un curso"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    actividades = Actividad.objects.filter(curso=curso, activa=True).order_by('fecha_entrega')
    
    # Estadísticas
    total_actividades = actividades.count()
    actividades_pendientes = actividades.filter(fecha_entrega__gte="2024-01-01").count() # Placeholder date logic
    
    context = {
        'curso': curso,
        'actividades': actividades,
        'total_actividades': total_actividades,
        'actividades_pendientes': actividades_pendientes,
    }
    
    return render(request, 'docentes/actividades.html', context)


@login_required
@role_required('docente')
def crear_actividad(request, curso_id):
    """Crear una nueva actividad para un curso"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    
    if request.method == 'POST':
        titulo = request.POST.get('titulo', '').strip()
        descripcion = request.POST.get('descripcion', '').strip()
        fecha_entrega = request.POST.get('fecha_entrega')
        hora_entrega = request.POST.get('hora_entrega', '23:59')
        puntaje_maximo = request.POST.get('puntaje_maximo', 5.0)
        permite_entrega_tardia = request.POST.get('permite_entrega_tardia') == 'on'
        penalizacion_tardia = request.POST.get('penalizacion_tardia', 0.0)
        archivo = request.FILES.get('archivo')
        
        # Validaciones
        if not titulo or not fecha_entrega:
            messages.error(request, 'El título y la fecha de entrega son obligatorios.')
            return redirect('actividades_curso', curso_id=curso.id)
        
        try:
            puntaje_maximo = float(puntaje_maximo)
            penalizacion_tardia = float(penalizacion_tardia)
            
            if puntaje_maximo < 0 or puntaje_maximo > 5:
                messages.error(request, 'El puntaje máximo debe estar entre 0 y 5.')
                return redirect('actividades_curso', curso_id=curso.id)
                
        except ValueError:
            messages.error(request, 'Puntaje y penalización deben ser números válidos.')
            return redirect('actividades_curso', curso_id=curso.id)
        
        try:
            actividad = Actividad.objects.create(
                curso=curso,
                titulo=titulo,
                descripcion=descripcion,
                fecha_entrega=fecha_entrega,
                hora_entrega=hora_entrega,
                puntaje_maximo=puntaje_maximo,
                permite_entrega_tardia=permite_entrega_tardia,
                penalizacion_tardia=penalizacion_tardia,
                archivo=archivo,
                activa=True
            )
            
            messages.success(request, f'Actividad "{actividad.titulo}" creada exitosamente.')
            
        except Exception as e:
            messages.error(request, f'Error al crear la actividad: {str(e)}')
        
        return redirect('actividades_curso', curso_id=curso.id)
    
    return redirect('actividades_curso', curso_id=curso.id)


@login_required
@role_required('docente')
def editar_actividad(request, actividad_id):
    """Editar una actividad existente"""
    actividad = get_object_or_404(Actividad, id=actividad_id, curso__docente=request.user)
    
    if request.method == 'POST':
        titulo = request.POST.get('titulo', '').strip()
        descripcion = request.POST.get('descripcion', '').strip()
        fecha_entrega = request.POST.get('fecha_entrega')
        hora_entrega = request.POST.get('hora_entrega', '23:59')
        puntaje_maximo = request.POST.get('puntaje_maximo', 5.0)
        permite_entrega_tardia = request.POST.get('permite_entrega_tardia') == 'on'
        penalizacion_tardia = request.POST.get('penalizacion_tardia', 0.0)
        archivo = request.FILES.get('archivo')
        
        # Validaciones
        if not titulo or not fecha_entrega:
            messages.error(request, 'El título y la fecha de entrega son obligatorios.')
            return redirect('actividades_curso', curso_id=actividad.curso.id)
        
        try:
            puntaje_maximo = float(puntaje_maximo)
            penalizacion_tardia = float(penalizacion_tardia)
            
            if puntaje_maximo < 0 or puntaje_maximo > 5:
                messages.error(request, 'El puntaje máximo debe estar entre 0 y 5.')
                return redirect('actividades_curso', curso_id=actividad.curso.id)
                
        except ValueError:
            messages.error(request, 'Puntaje y penalización deben ser números válidos.')
            return redirect('actividades_curso', curso_id=actividad.curso.id)
        
        try:
            actividad.titulo = titulo
            actividad.descripcion = descripcion
            actividad.fecha_entrega = fecha_entrega
            actividad.hora_entrega = hora_entrega
            actividad.puntaje_maximo = puntaje_maximo
            actividad.permite_entrega_tardia = permite_entrega_tardia
            actividad.penalizacion_tardia = penalizacion_tardia
            
            if archivo:
                actividad.archivo = archivo
            
            actividad.save()
            
            messages.success(request, f'Actividad "{actividad.titulo}" actualizada exitosamente.')
            
        except Exception as e:
            messages.error(request, f'Error al actualizar la actividad: {str(e)}')
        
        return redirect('actividades_curso', curso_id=actividad.curso.id)
    
    return redirect('actividades_curso', curso_id=actividad.curso.id)


@login_required
@role_required('docente')
def eliminar_actividad(request, actividad_id):
    """Eliminar (desactivar) una actividad"""
    actividad = get_object_or_404(Actividad, id=actividad_id, curso__docente=request.user)
    
    if request.method == 'POST':
        titulo_actividad = actividad.titulo
        curso_id = actividad.curso.id
        
        # Soft delete
        actividad.activa = False
        actividad.save()
        
        messages.success(request, f'Actividad "{titulo_actividad}" eliminada exitosamente.')
        return redirect('actividades_curso', curso_id=curso_id)
    
    # Si es GET, redirigir
    return redirect('actividades_curso', curso_id=actividad.curso.id)


@login_required
@role_required('docente')
def toggle_actividad(request, actividad_id):
    """Activar/Desactivar una actividad"""
    actividad = get_object_or_404(Actividad, id=actividad_id, curso__docente=request.user)
    
    actividad.activa = not actividad.activa
    actividad.save()
    
    estado = "activada" if actividad.activa else "desactivada"
    messages.success(request, f'Actividad "{actividad.titulo}" {estado} exitosamente.')
    
    return redirect('actividades_curso', curso_id=actividad.curso.id)


@login_required
@role_required('docente')
def entregas_actividad(request, actividad_id):
    """Ver todas las entregas de una actividad"""
    actividad = get_object_or_404(Actividad, id=actividad_id, curso__docente=request.user)
    entregas = EntregaActividad.objects.filter(actividad=actividad).select_related('estudiante').order_by('-fecha_entrega')
    
    # Estadísticas
    total_entregas = entregas.count()
    entregas_calificadas = entregas.filter(estado='calificada').count()
    entregas_pendientes = entregas.exclude(estado='calificada').count()
    # entregas_tardias = entregas.filter(fecha_limite_superada=True).count() # Si tienes este campo
    entregas_tardias = 0
    
    context = {
        'actividad': actividad,
        'entregas': entregas,
        'total_entregas': total_entregas,
        'entregas_calificadas': entregas_calificadas,
        'entregas_pendientes': entregas_pendientes,
        'entregas_tardias': entregas_tardias,
    }
    
    return render(request, 'docentes/entregas_actividad.html', context)


@login_required
@role_required('docente')
def calificar_entrega(request, entrega_id):
    """Calificar una entrega de actividad"""
    entrega = get_object_or_404(EntregaActividad, id=entrega_id, actividad__curso__docente=request.user)
    
    if request.method == 'POST':
        calificacion = request.POST.get('calificacion')
        comentarios = request.POST.get('comentarios', '').strip()
        
        try:
            calificacion = float(calificacion)
            
            if calificacion < 0 or calificacion > 5:
                messages.error(request, 'La calificación debe estar entre 0 y 5.')
                return redirect('entregas_actividad', actividad_id=entrega.actividad.id)
            
            entrega.calificacion = calificacion
            entrega.comentarios = comentarios
            entrega.estado = 'calificada'
            entrega.save()
            
            messages.success(request, f'Entrega de {entrega.estudiante.nombres} calificada exitosamente.')
            
        except ValueError:
            messages.error(request, 'La calificación debe ser un número válido.')
        except Exception as e:
            messages.error(request, f'Error al calificar: {str(e)}')
        
        return redirect('entregas_actividad', actividad_id=entrega.actividad.id)
    
    return redirect('entregas_actividad', actividad_id=entrega.actividad.id)


@login_required
@role_required('docente')
def descargar_entrega(request, entrega_id):
    """Descargar el archivo de una entrega"""
    entrega = get_object_or_404(EntregaActividad, id=entrega_id, actividad__curso__docente=request.user)
    
    if entrega.archivo_entregado:
        try:
            response = FileResponse(entrega.archivo_entregado.open('rb'))
            response['Content-Disposition'] = f'attachment; filename="{os.path.basename(entrega.archivo_entregado.name)}"'
            return response
        except Exception as e:
            messages.error(request, f'Error al descargar el archivo: {str(e)}')
            return redirect('entregas_actividad', actividad_id=entrega.actividad.id)
    else:
        raise Http404("Archivo no encontrado")


# ===== OTRAS VISTAS =====

@login_required
@role_required('docente')
def estudiantes_docente(request):
    '''Lista de estudiantes de los cursos del docente'''
    # Obtener inscripciones de los cursos del docente
    inscripciones = Inscripcion.objects.filter(
        curso__docente=request.user
    ).select_related('estudiante', 'curso').order_by('estudiante__nombres')
    
    # Contar estudiantes únicos
    estudiantes_ids = inscripciones.values_list('estudiante_id', flat=True).distinct()
    total_estudiantes_unicos = estudiantes_ids.count()
    
    context = {
        'inscripciones': inscripciones,
        'total_estudiantes_unicos': total_estudiantes_unicos,
    }
    return render(request, 'docentes/estudiantes.html', context)


@login_required
@role_required('docente')
def reportes_docente(request):
    '''Vista de reportes del docente'''
    return render(request, 'docentes/reportes.html', {})


@login_required
@role_required('docente')
def calificaciones_docente(request):
    '''Vista de todas las calificaciones del docente'''
    # Obtener todos los cursos del docente
    cursos = Curso.objects.filter(docente=request.user, activo=True)
    
    # Filtros
    curso_id = request.GET.get('curso')
    estado = request.GET.get('estado')
    
    # Base query - todas las entregas de cursos del docente
    entregas = EntregaActividad.objects.filter(
        actividad__curso__docente=request.user
    ).select_related('actividad', 'actividad__curso', 'estudiante')
    
    # Aplicar filtros
    if curso_id:
        entregas = entregas.filter(actividad__curso_id=curso_id)
    
    if estado:
        entregas = entregas.filter(estado=estado)
    
    # Ordenar por fecha de entrega descendente
    entregas = entregas.order_by('-fecha_entrega')
    
    # Estadísticas
    total_entregas = entregas.count()
    calificadas = entregas.filter(estado='calificada').count()
    pendientes = entregas.exclude(estado='calificada').count()
    promedio = entregas.filter(calificacion__isnull=False).aggregate(Avg('calificacion'))['calificacion__avg'] or 0
    
    context = {
        'entregas': entregas[:100],  # Limitar a 100 para performance
        'cursos': cursos,
        'total_entregas': total_entregas,
        'calificadas': calificadas,
        'pendientes': pendientes,
        'promedio': round(promedio, 2),
        'curso_seleccionado': curso_id,
        'estado_seleccionado': estado,
    }
    return render(request, 'docentes/calificaciones.html', context)


@login_required
@role_required('docente')
def recursos_docente(request):
    '''Vista de recursos/materiales didácticos del docente'''
    # Obtener cursos del docente
    cursos = Curso.objects.filter(docente=request.user, activo=True)
    
    # Obtener materiales
    materiales = MaterialDidactico.objects.filter(
        curso__docente=request.user
    ).select_related('curso').order_by('-fecha_subida')
    
    # Filtro por curso
    curso_id = request.GET.get('curso')
    if curso_id:
        materiales = materiales.filter(curso_id=curso_id)
    
    # Estadísticas
    total_materiales = materiales.count()
    
    context = {
        'materiales': materiales,
        'cursos': cursos,
        'total_materiales': total_materiales,
        'curso_seleccionado': curso_id,
    }
    return render(request, 'docentes/recursos.html', context)


# ===== CÓDIGOS DE INSCRIPCIÓN =====

@login_required
@role_required('docente')
def generar_codigos_inscripcion(request):
    """Genera códigos de inscripción para un curso"""
    print("DEBUG: Función generar_codigos_inscripcion llamada")
    print(f"DEBUG: Método: {request.method}")
    
    if request.method == 'POST':
        print("DEBUG: Es POST")
        try:
            curso_id = request.POST.get('curso_id')
            cantidad = int(request.POST.get('cantidad', 10))
            dias_validez = int(request.POST.get('dias_validez', 30))
            notas = request.POST.get('notas', '')
            
            print(f"DEBUG: curso_id={curso_id}, cantidad={cantidad}, dias_validez={dias_validez}")
            
            # Validar curso
            curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
            print(f"DEBUG: Curso encontrado: {curso.nombre}")
            
            # Validar cantidad
            if cantidad < 1 or cantidad > 100:
                messages.error(request, 'La cantidad debe estar entre 1 y 100')
                return redirect('mis_cursos')
            
            # Generar códigos
            from kenturapp.models import CodigoInscripcion
            from datetime import timedelta
            
            codigos_generados = []
            fecha_vencimiento = timezone.now() + timedelta(days=dias_validez)
            
            print(f"DEBUG: Generando {cantidad} códigos...")
            for i in range(cantidad):
                codigo = CodigoInscripcion.objects.create(
                    curso=curso,
                    generado_por=request.user,
                    fecha_vencimiento=fecha_vencimiento,
                    notas=notas
                )
                codigos_generados.append(codigo.codigo)
            
            print(f"DEBUG: Se generaron {len(codigos_generados)} códigos")
            print(f"DEBUG: Códigos: {codigos_generados[:3]}...")  # Solo primeros 3
            
            # Crear archivo de texto
            from django.http import HttpResponse
            
            response = HttpResponse(content_type='text/plain; charset=utf-8')
            response['Content-Disposition'] = f'attachment; filename="codigos_{curso.codigo}_{timezone.now().strftime("%Y%m%d_%H%M%S")}.txt"'
            
            # Contenido del archivo
            contenido = f"""
╔══════════════════════════════════════════════════════════════╗
║          CÓDIGOS DE INSCRIPCIÓN - KENTUR                     ║
╚══════════════════════════════════════════════════════════════╝

Curso: {curso.nombre}
Código del Curso: {curso.codigo}
Docente: {request.user.nombres} {request.user.apellidos}

Fecha de Generación: {timezone.now().strftime('%d/%m/%Y %H:%M')}
Válidos hasta: {fecha_vencimiento.strftime('%d/%m/%Y %H:%M')}
Cantidad de códigos: {cantidad}

{f'Notas: {notas}' if notas else ''}

══════════════════════════════════════════════════════════════
                    CÓDIGOS DE INSCRIPCIÓN
══════════════════════════════════════════════════════════════

"""
            
            for idx, codigo in enumerate(codigos_generados, 1):
                contenido += f"{idx:3d}. {codigo}\n"
            
            contenido += f"""
══════════════════════════════════════════════════════════════

INSTRUCCIONES PARA LOS ESTUDIANTES:
1. Ingresar a la plataforma Kentur
2. Ir a "Inscribirse a un curso"
3. Ingresar el código de inscripción
4. Esperar la aprobación del docente

IMPORTANTE:
- Cada código solo puede ser usado UNA vez
- Los códigos expiran el {fecha_vencimiento.strftime('%d/%m/%Y')}
- Guarda este archivo en un lugar seguro

══════════════════════════════════════════════════════════════
                    Generado por Kentur
══════════════════════════════════════════════════════════════
"""
            
            response.write(contenido)
            
            print("DEBUG: Archivo generado, retornando response")
            return response
            
        except Exception as e:
            print(f"DEBUG ERROR: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
            messages.error(request, f'Error al generar códigos: {str(e)}')
            return redirect('mis_cursos')
    
    print("DEBUG: No es POST, redirigiendo")
    return redirect('mis_cursos')



@login_required
@role_required('docente')
def ver_codigos_curso(request, curso_id):
    """Ver todos los códigos generados para un curso"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    
    from kenturapp.models import CodigoInscripcion
    codigos = CodigoInscripcion.objects.filter(curso=curso).order_by('-fecha_generacion')
    
    # Estadísticas
    total_codigos = codigos.count()
    codigos_activos = codigos.filter(estado='activo').count()
    codigos_usados = codigos.filter(estado='usado').count()
    codigos_vencidos = codigos.filter(estado='vencido').count()
    
    context = {
        'curso': curso,
        'codigos': codigos,
        'total_codigos': total_codigos,
        'codigos_activos': codigos_activos,
        'codigos_usados': codigos_usados,
        'codigos_vencidos': codigos_vencidos,
    }
    
    return render(request, 'docentes/codigos_curso.html', context)


@login_required
@role_required('docente')
def estudiantes_curso(request, curso_id):
    """Ver lista de estudiantes inscritos en un curso"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    
    from kenturapp.models import Inscripcion
    
    # Obtener todas las inscripciones del curso
    inscripciones = Inscripcion.objects.filter(curso=curso).select_related('estudiante').order_by('-fecha_inscripcion')
    
    # Estadísticas
    total_estudiantes = inscripciones.count()
    aprobados = inscripciones.filter(estado='aprobado').count()
    pendientes = inscripciones.filter(estado='pendiente').count()
    rechazados = inscripciones.filter(estado='rechazado').count()
    
    context = {
        'curso': curso,
        'inscripciones': inscripciones,
        'total_estudiantes': total_estudiantes,
        'aprobados': aprobados,
        'pendientes': pendientes,
        'rechazados': rechazados,
    }
    
    return render(request, 'docentes/estudiantes_curso.html', context)




@login_required
@role_required('docente')
def subir_recurso(request):
    '''Subir un nuevo material didáctico'''
    if request.method == 'POST':
        curso_id = request.POST.get('curso_id')
        titulo = request.POST.get('titulo', '').strip()
        descripcion = request.POST.get('descripcion', '').strip()
        tipo = request.POST.get('tipo', 'documento')
        archivo = request.FILES.get('archivo')
        
        # Validaciones
        if not curso_id or not titulo:
            messages.error(request, 'El curso y título son obligatorios.')
            return redirect('recursos_docente')
        
        curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
        
        try:
            MaterialDidactico.objects.create(
                curso=curso,
                titulo=titulo,
                descripcion=descripcion,
                tipo=tipo,
                archivo=archivo
            )
            messages.success(request, f'Material {titulo} subido exitosamente.')
        except Exception as e:
            messages.error(request, f'Error al subir el material: {str(e)}')
        
        return redirect('recursos_docente')
    
    return redirect('recursos_docente')


@login_required
@role_required('docente')
def eliminar_recurso(request, material_id):
    '''Eliminar un material didáctico'''
    material = get_object_or_404(MaterialDidactico, id=material_id, curso__docente=request.user)
    
    if request.method == 'POST':
        titulo = material.titulo
        material.delete()
        messages.success(request, f'Material {titulo} eliminado exitosamente.')
        return redirect('recursos_docente')
    
    return redirect('recursos_docente')

@login_required
@role_required('docente')
def list_asignaciones(request):
    """Listar asignaciones de cursos al docente"""
    asignaciones = AsignacionCurso.objects.filter(docente=request.user).order_by('-fecha_asignacion')
    
    context = {
        'asignaciones': asignaciones,
        'total_asignaciones': asignaciones.count(),
        'activas': asignaciones.filter(estado='activo').count(),
    }
    return render(request, 'docentes/asignaciones.html', context)

@login_required
@role_required('docente')
def detalle_asignacion(request, asignacion_id):
    """Detalle de una asignación con códigos generados"""
    asignacion = get_object_or_404(AsignacionCurso, id=asignacion_id, docente=request.user)
    codigos = asignacion.curso.codigos_inscripcion.filter(estado='activo').order_by('-fecha_generacion')
    
    context = {
        'asignacion': asignacion,
        'codigos': codigos,
        'codigos_disponibles': asignacion.codigos_disponibles(),
        'porcentaje_inscripcion': asignacion.porcentaje_inscripcion(),
    }
    return render(request, 'docentes/detalle_asignacion.html', context)

@login_required
@role_required('docente')
def copiar_codigo(request, codigo_id):
    """Copiar código al portapapeles (AJAX)"""
    codigo = get_object_or_404(CodigoInscripcion, id=codigo_id, curso__asignaciones__docente=request.user)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'codigo': codigo.codigo,
            'estado': codigo.estado,
        })
    return JsonResponse({'error': 'Método no permitido'}, status=400)

@login_required
@role_required('docente')
def nueva_actividad(request, curso_id):
    """Página completa para crear una nueva actividad"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    
    if request.method == 'POST':
        titulo = request.POST.get('titulo')
        descripcion = request.POST.get('descripcion')
        tipo = request.POST.get('tipo')
        fecha_entrega = request.POST.get('fecha_entrega')
        hora_entrega = request.POST.get('hora_entrega', '23:59:00')
        ponderacion = float(request.POST.get('ponderacion', 0))
        puntaje_maximo = float(request.POST.get('puntaje_maximo', 5))
        permite_entrega_tardia = request.POST.get('permite_entrega_tardia') == 'on'
        penalizacion_tardia = float(request.POST.get('penalizacion_tardia', 0)) if permite_entrega_tardia else 0
        archivo = request.FILES.get('archivo')
        
        try:
            actividad = Actividad.objects.create(
                curso=curso,
                titulo=titulo,
                descripcion=descripcion,
                tipo=tipo,
                fecha_entrega=fecha_entrega,
                hora_entrega=hora_entrega,
                ponderacion=ponderacion,
                puntaje_maximo=puntaje_maximo,
                permite_entrega_tardia=permite_entrega_tardia,
                penalizacion_tardia=penalizacion_tardia,
                archivo=archivo,
                activa=True
            )
            messages.success(request, f'✓ Actividad "{titulo}" creada exitosamente.')
            return redirect('detalle_curso_docente', curso_id=curso_id)
        except Exception as e:
            messages.error(request, f'Error al crear actividad: {str(e)}')
    
    context = {
        'curso': curso,
        'tipos_actividad': Actividad.TIPO_CHOICES,
    }
    return render(request, 'docentes/nueva_actividad.html', context)


@login_required
@role_required('docente')
def nuevo_examen(request, curso_id):
    """Página completa para crear un nuevo examen y banco de preguntas"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    banco_preguntas = BancoPreguntas.objects.filter(creado_por=request.user).order_by('-fecha_creacion')
    
    if request.method == 'POST':
        titulo = request.POST.get('titulo')
        descripcion = request.POST.get('descripcion')
        tipo_examen = request.POST.get('tipo_examen')
        fecha_inicio = request.POST.get('fecha_inicio')
        fecha_fin = request.POST.get('fecha_fin')
        duracion_minutos = int(request.POST.get('duracion_minutos') or 0)
        intentos_permitidos = int(request.POST.get('intentos_permitidos', 1))
        requiere_camara = request.POST.get('requiere_camara') == 'on'
        permite_regresar = request.POST.get('permite_regresar') == 'on'
        mostrar_resultados = request.POST.get('mostrar_resultados') == 'on'
        ponderacion_curso = float(request.POST.get('ponderacion_curso') or 0)
        nota_minima_aprobacion = float(request.POST.get('nota_minima_aprobacion', 3))
        
        try:
            # Convertir strings a datetime con timezone
            fecha_inicio_dt = timezone.make_aware(datetime.fromisoformat(fecha_inicio.replace('T', ' ')))
            fecha_fin_dt = timezone.make_aware(datetime.fromisoformat(fecha_fin.replace('T', ' ')))
            
            examen = Examen.objects.create(
                curso=curso,
                titulo=titulo,
                descripcion=descripcion,
                tipo_examen=tipo_examen,
                fecha_inicio=fecha_inicio_dt,
                fecha_fin=fecha_fin_dt,
                duracion_minutos=duracion_minutos,
                intentos_permitidos=intentos_permitidos,
                requiere_camara=requiere_camara,
                permite_regresar=permite_regresar,
                mostrar_resultados=mostrar_resultados,
                ponderacion_curso=ponderacion_curso,
                nota_minima_aprobacion=nota_minima_aprobacion,
                creado_por=request.user,
                estado='borrador'
            )
            messages.success(request, f'✓ Examen "{titulo}" creado. Ahora agrega preguntas.')
            return redirect('editar_examen', examen_id=examen.id)
        except Exception as e:
            messages.error(request, f'Error al crear examen: {str(e)}')
    
    context = {
        'curso': curso,
        'banco_preguntas': banco_preguntas,
        'tipos_examen': Examen.TIPO_EXAMEN_CHOICES,
    }
    return render(request, 'docentes/nuevo_examen.html', context)


@login_required
@role_required('docente')
def editar_examen(request, examen_id):
    """Editar examen y agregar preguntas del banco o crear nuevas"""
    examen = get_object_or_404(Examen, id=examen_id, creado_por=request.user)
    preguntas = examen.preguntas_banco.all().order_by('orden')
    
    # Obtener bancos de preguntas del docente
    bancos = BancoDocente.objects.filter(docente=request.user, activo=True).order_by('-fecha_creacion')
    
    # Obtener banco_id del query string si existe (para mostrar preguntas de un banco específico)
    banco_id = request.GET.get('banco_id')
    banco_preguntas = None
    banco_seleccionado = None
    
    if banco_id:
        try:
            banco_seleccionado = BancoDocente.objects.get(id=banco_id, docente=request.user)
            banco_preguntas = banco_seleccionado.preguntas.all().order_by('-fecha_creacion')
        except BancoDocente.DoesNotExist:
            pass
    
    context = {
        'examen': examen,
        'curso': examen.curso,
        'preguntas': preguntas,
        'bancos': bancos,
        'banco_seleccionado': banco_seleccionado,
        'banco_preguntas': banco_preguntas,
        'tipos_pregunta_banco': BancoPreguntas.TIPO_PREGUNTA_CHOICES,
    }
    return render(request, 'docentes/editar_examen.html', context)


@login_required
@role_required('docente')
def agregar_pregunta_a_examen(request, examen_id, pregunta_id):
    """Agregar una pregunta del banco al examen"""
    from kenturapp.models import PreguntaExamen, OpcionRespuesta
    import json
    
    try:
        examen = get_object_or_404(Examen, id=examen_id, creado_por=request.user)
        pregunta = get_object_or_404(BancoPreguntas, id=pregunta_id, banco__docente=request.user)
        
        # Validar que la pregunta tenga datos básicos
        if not pregunta.titulo or not pregunta.tipo_pregunta:
            raise ValueError('La pregunta debe tener título y tipo válidos')
        
        # Obtener el próximo número de orden
        ultima_orden = max(
            examen.preguntas.aggregate(Max('orden'))['orden__max'] or 0,
            examen.preguntas_banco.aggregate(Max('orden'))['orden__max'] or 0
        ) + 1
        
        # Crear en ExamenPreguntaBanco
        epb, created_epb = ExamenPreguntaBanco.objects.get_or_create(
            examen=examen,
            pregunta_banco=pregunta,
            defaults={'orden': ultima_orden, 'puntaje_asignado': pregunta.puntaje_sugerido or 1.0}
        )
        
        # Verificar si PreguntaExamen ya existe
        pregunta_examen_exists = PreguntaExamen.objects.filter(examen=examen, pregunta_banco=pregunta).exists()
        
        created_examen = False
        if not pregunta_examen_exists:
            pregunta_examen = PreguntaExamen.objects.create(
                examen=examen, orden=ultima_orden, pregunta_banco=pregunta,
                titulo=pregunta.titulo, descripcion=pregunta.descripcion,
                tipo_pregunta=pregunta.tipo_pregunta,
                puntaje=pregunta.puntaje_sugerido or 1.0, es_del_banco=True,
            )
            created_examen = True
            
            # Copiar opciones si es selección
            if pregunta.tipo_pregunta in ['seleccion_simple', 'seleccion_extendida']:
                opciones_banco = pregunta.opciones_seleccion.all()
                if opciones_banco.exists():
                    for opcion_banco in opciones_banco:
                        try:
                            OpcionRespuesta.objects.get_or_create(
                                pregunta=pregunta_examen, orden=opcion_banco.orden,
                                defaults={'texto': opcion_banco.texto, 'es_correcta': opcion_banco.es_correcta,}
                            )
                        except Exception as e:
                            print(f'Error opción: {e}')
                            continue
        else:
            pregunta_examen = PreguntaExamen.objects.get(examen=examen, pregunta_banco=pregunta)
        
        # Recalcular puntaje
        try:
            examen.calcular_puntaje_total()
        except Exception as e:
            print(f'Error puntaje: {e}')
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': '✓ Agregada' if created_examen else 'Ya existía',
                'pregunta_id': pregunta_id,
            })
        
        msg = f'✓ "{pregunta.titulo}" agregada' if created_examen else f'ℹ️ "{pregunta.titulo}" ya existía'
        messages.success(request, msg) if created_examen else messages.info(request, msg)
        return redirect('editar_examen', examen_id=examen_id)
        
    except Exception as e:
        error_msg = f'Error: {str(e)}'
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': error_msg}, status=500)
        messages.error(request, error_msg)
        return redirect('editar_examen', examen_id=examen_id)


@login_required
@role_required('docente')
def agregar_todas_preguntas_banco(request, examen_id, banco_id):
    """Agregar todas las preguntas de un banco al examen"""
    from kenturapp.models import PreguntaExamen, OpcionRespuesta
    
    try:
        examen = get_object_or_404(Examen, id=examen_id, creado_por=request.user)
        banco = get_object_or_404(BancoDocente, id=banco_id, docente=request.user)
        
        # Validar que el banco tenga preguntas
        preguntas_banco = banco.preguntas.all()
        if not preguntas_banco.exists():
            error_msg = f'El banco "{banco.nombre}" no tiene preguntas'
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'message': error_msg}, status=400)
            messages.warning(request, error_msg)
            return redirect('editar_examen', examen_id=examen_id)
        
        # Obtener el próximo número de orden
        ultima_orden = max(
            examen.preguntas.aggregate(Max('orden'))['orden__max'] or 0,
            examen.preguntas_banco.aggregate(Max('orden'))['orden__max'] or 0
        )
        
        preguntas_agregadas = 0
        preguntas_ya_existentes = 0
        preguntas_con_error = 0
        
        for i, pregunta in enumerate(preguntas_banco, start=1):
            try:
                nueva_orden = ultima_orden + i
                
                # Validar
                if not pregunta.titulo or not pregunta.tipo_pregunta:
                    preguntas_con_error += 1
                    continue
                
                # Crear ExamenPreguntaBanco
                epb, created_epb = ExamenPreguntaBanco.objects.get_or_create(
                    examen=examen, pregunta_banco=pregunta,
                    defaults={'orden': nueva_orden, 'puntaje_asignado': pregunta.puntaje_sugerido or 1.0}
                )
                
                # Verificar si existe PreguntaExamen
                pregunta_examen_exists = PreguntaExamen.objects.filter(examen=examen, pregunta_banco=pregunta).exists()
                
                if not pregunta_examen_exists:
                    pregunta_examen = PreguntaExamen.objects.create(
                        examen=examen, orden=nueva_orden, pregunta_banco=pregunta,
                        titulo=pregunta.titulo, descripcion=pregunta.descripcion,
                        tipo_pregunta=pregunta.tipo_pregunta,
                        puntaje=pregunta.puntaje_sugerido or 1.0, es_del_banco=True,
                    )
                    
                    # Copiar opciones
                    if pregunta.tipo_pregunta in ['seleccion_simple', 'seleccion_extendida']:
                        opciones_banco = pregunta.opciones_seleccion.all()
                        if opciones_banco.exists():
                            for opcion_banco in opciones_banco:
                                try:
                                    OpcionRespuesta.objects.get_or_create(
                                        pregunta=pregunta_examen, orden=opcion_banco.orden,
                                        defaults={'texto': opcion_banco.texto, 'es_correcta': opcion_banco.es_correcta,}
                                    )
                                except Exception as e:
                                    print(f'Error opción: {e}')
                                    continue
                    
                    preguntas_agregadas += 1
                else:
                    preguntas_ya_existentes += 1
                    
            except Exception as e:
                print(f'Error: {e}')
                preguntas_con_error += 1
                continue
        
        # Recalcular puntaje
        try:
            examen.calcular_puntaje_total()
        except Exception as e:
            print(f'Error puntaje: {e}')
        
        # Mensaje
        msg_parts = []
        if preguntas_agregadas > 0:
            msg_parts.append(f'✓ {preguntas_agregadas} agregada(s)')
        if preguntas_ya_existentes > 0:
            msg_parts.append(f'{preguntas_ya_existentes} ya existía(n)')
        if preguntas_con_error > 0:
            msg_parts.append(f'⚠️ {preguntas_con_error} error(es)')
        
        final_message = ' | '.join(msg_parts) if msg_parts else 'No se agregaron preguntas'
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': preguntas_agregadas > 0,
                'message': final_message,
                'preguntas_agregadas': preguntas_agregadas,
                'preguntas_existentes': preguntas_ya_existentes,
                'preguntas_error': preguntas_con_error,
            })
        
        if preguntas_agregadas > 0:
            messages.success(request, final_message)
        else:
            messages.warning(request, final_message)
        
        return redirect('editar_examen', examen_id=examen_id)
        
    except Exception as e:
        error_msg = f'Error: {str(e)}'
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': error_msg}, status=500)
        messages.error(request, error_msg)
        return redirect('editar_examen', examen_id=examen_id)


@login_required
@role_required('docente')
def ver_pregunta_examen(request, examen_id, epb_id):
    """Ver detalles de una pregunta en el examen"""
    examen = get_object_or_404(Examen, id=examen_id, creado_por=request.user)
    epb = get_object_or_404(ExamenPreguntaBanco, id=epb_id, examen=examen)
    pregunta = epb.pregunta_banco
    
    # Obtener opciones/parejas según el tipo de pregunta
    opciones = pregunta.get_opciones()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        html = f"""
        <div class="modal-header">
            <h5 class="modal-title">Pregunta #{epb.orden}</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
        </div>
        <div class="modal-body">
            <div class="mb-3">
                <strong>Título:</strong>
                <p>{pregunta.titulo}</p>
            </div>
            <div class="mb-3">
                <strong>Tipo:</strong>
                <span class="badge bg-secondary">{pregunta.get_tipo_pregunta_display()}</span>
            </div>
            <div class="mb-3">
                <strong>Descripción:</strong>
                <p>{pregunta.descripcion or 'Sin descripción'}</p>
            </div>
            <div class="mb-3">
                <strong>Materia:</strong>
                <span class="badge bg-info">{pregunta.materia}</span>
            </div>
            <div class="mb-3">
                <strong>Nivel de Dificultad:</strong>
                <span class="badge bg-warning">{pregunta.get_nivel_dificultad_display()}</span>
            </div>
            <div class="mb-3">
                <strong>Puntaje Asignado:</strong>
                <span class="badge bg-success">{epb.puntaje_asignado} pts</span>
            </div>
        </div>
        """
        return JsonResponse({'html': html})
    
    return redirect('editar_examen', examen_id=examen_id)


@login_required
@role_required('docente')
def eliminar_pregunta_de_examen(request, examen_id, epb_id):
    """Eliminar una pregunta del examen"""
    examen = get_object_or_404(Examen, id=examen_id, creado_por=request.user)
    epb = get_object_or_404(ExamenPreguntaBanco, id=epb_id, examen=examen)
    
    titulo_pregunta = epb.pregunta_banco.titulo
    epb.delete()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': 'Pregunta eliminada del examen'
        })
    
    messages.success(request, f'Pregunta "{titulo_pregunta}" eliminada del examen')
    return redirect('editar_examen', examen_id=examen_id)


@login_required
@role_required('docente')
@login_required
@role_required('docente')
def crear_pregunta_banco(request, banco_id):
    """Crear una pregunta en el banco de preguntas con opciones específicas según tipo"""
    banco = get_object_or_404(BancoDocente, id=banco_id, docente=request.user)
    
    if request.method == 'POST':
        titulo = request.POST.get('titulo', '').strip()
        descripcion = request.POST.get('descripcion', '').strip()
        tipo_pregunta = request.POST.get('tipo_pregunta', '')
        nivel_dificultad = request.POST.get('nivel_dificultad', 'medio')
        palabra_correcta = request.POST.get('palabra_correcta', '').strip()  # Para selector_palabras
        distractores = request.POST.get('distractores', '').strip()  # Para selector_palabras
        
        # Validar datos básicos
        if not titulo or not tipo_pregunta:
            messages.error(request, 'Por favor completa los campos requeridos.')
            return redirect('ver_banco_preguntas', banco_id=banco.id)
        
        try:
            # Crear pregunta base
            pregunta = BancoPreguntas.objects.create(
                banco=banco,
                titulo=titulo,
                descripcion=descripcion,
                materia=banco.materia or 'Sin especificar',
                tipo_pregunta=tipo_pregunta,
                nivel_dificultad=nivel_dificultad,
                creado_por=request.user,
                activa=True
            )
            
            # Procesar opciones según tipo de pregunta
            if tipo_pregunta in ['seleccion_simple', 'seleccion_extendida']:
                # Manejar opciones múltiples
                respuesta_correcta = request.POST.get('respuesta_correcta', '')
                num_opciones = 4 if tipo_pregunta == 'seleccion_simple' else 5
                letras = ['A', 'B', 'C', 'D', 'E'][:num_opciones]
                
                for orden, letra in enumerate(letras, start=1):
                    texto_opcion = request.POST.get(f'opcion_{letra.lower()}', '').strip()
                    if texto_opcion:
                        OpcionBancoPreguntas.objects.create(
                            pregunta=pregunta,
                            letra=letra,
                            texto=texto_opcion,
                            es_correcta=(letra == respuesta_correcta),
                            orden=orden
                        )
            
            elif tipo_pregunta == 'emparejar':
                # Manejar pares para emparejar
                pair_index = 1
                while True:
                    izquierda = request.POST.get(f'izquierda_{pair_index}', '').strip()
                    derecha = request.POST.get(f'derecha_{pair_index}', '').strip()
                    
                    if not izquierda or not derecha:
                        break
                    
                    ParejaEmparejarBanco.objects.create(
                        pregunta=pregunta,
                        columna_izquierda=izquierda,
                        columna_derecha=derecha,
                        orden=pair_index
                    )
                    pair_index += 1
                
                if pair_index < 4:  # Mínimo 3 pares
                    pregunta.delete()
                    messages.error(request, 'Se requieren al menos 3 pares para emparejar.')
                    return redirect('ver_banco_preguntas', banco_id=banco.id)
            
            elif tipo_pregunta == 'selector_palabras':
                # Manejar palabras para selector
                if not palabra_correcta or not distractores:
                    pregunta.delete()
                    messages.error(request, 'Palabra correcta y distractores son requeridos.')
                    return redirect('ver_banco_preguntas', banco_id=banco.id)
                
                lista_distractores = [d.strip() for d in distractores.split(',') if d.strip()]
                
                SelectorPalabrasBanco.objects.create(
                    pregunta=pregunta,
                    texto_base=titulo,  # El texto ya está en titulo
                    palabra_correcta=palabra_correcta,
                    palabras_distractor=lista_distractores,
                    orden=1
                )
            
            # verdadero_falso y ensayo no requieren opciones adicionales
            
            messages.success(request, f'✓ Pregunta "{titulo}" agregada al banco "{banco.nombre}" correctamente.')
            return redirect('ver_banco_preguntas', banco_id=banco.id)
            
        except Exception as e:
            messages.error(request, f'Error al crear la pregunta: {str(e)}')
            return redirect('ver_banco_preguntas', banco_id=banco.id)
    
    context = {
        'banco': banco,
        'tipos_pregunta': BancoPreguntas.TIPO_PREGUNTA_CHOICES,
        'niveles': [
            ('facil', 'Fácil'),
            ('medio', 'Medio'),
            ('dificil', 'Difícil'),
            ('experto', 'Experto'),
        ],
    }
    return render(request, 'docentes/crear_pregunta_banco.html', context)


@login_required
@role_required('docente')
def banco_preguntas_docente(request):
    """Ver bancos de preguntas del docente y opción de crear uno nuevo"""
    if request.method == 'POST':
        nombre = request.POST.get('nombre_banco', '').strip()
        descripcion = request.POST.get('descripcion_banco', '').strip()
        materia = request.POST.get('materia_banco', '').strip()
        
        if not nombre:
            messages.error(request, 'El nombre del banco es requerido.')
            return redirect('banco_preguntas_docente')
        
        # Validar que no exista un banco con el mismo nombre para este docente
        if BancoDocente.objects.filter(docente=request.user, nombre=nombre).exists():
            messages.error(request, f'Ya tienes un banco llamado "{nombre}".')
            return redirect('banco_preguntas_docente')
        
        try:
            banco = BancoDocente.objects.create(
                docente=request.user,
                nombre=nombre,
                descripcion=descripcion,
                materia=materia,
                activo=True
            )
            messages.success(request, f'✓ Banco "{nombre}" creado exitosamente.')
            return redirect('ver_banco_preguntas', banco_id=banco.id)
        except Exception as e:
            messages.error(request, f'Error al crear banco: {str(e)}')
            return redirect('banco_preguntas_docente')
    
    # GET - Listar bancos
    bancos = BancoDocente.objects.filter(docente=request.user, activo=True).order_by('-fecha_creacion')
    
    context = {
        'bancos': bancos,
        'total_bancos': bancos.count(),
    }
    return render(request, 'docentes/banco_preguntas.html', context)


@login_required
@role_required('docente')
def ver_banco_preguntas(request, banco_id):
    """Ver preguntas dentro de un banco específico"""
    banco = get_object_or_404(BancoDocente, id=banco_id, docente=request.user)
    preguntas = banco.preguntas.all().order_by('-fecha_creacion')
    
    # Filtros
    tipo_filter = request.GET.get('tipo')
    if tipo_filter:
        preguntas = preguntas.filter(tipo_pregunta=tipo_filter)
    
    context = {
        'banco': banco,
        'preguntas': preguntas,
        'total': preguntas.count(),
        'tipos': BancoPreguntas.TIPO_PREGUNTA_CHOICES,
        'tipo_filtro': tipo_filter,
    }
    return render(request, 'docentes/ver_banco_preguntas.html', context)


@login_required
@role_required('docente')
def crear_actividad(request, curso_id):
    """Crea una nueva actividad en el curso"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    
    if request.method == 'POST':
        titulo = request.POST.get('titulo')
        descripcion = request.POST.get('descripcion')
        tipo = request.POST.get('tipo')
        fecha_entrega = request.POST.get('fecha_entrega')
        hora_entrega = request.POST.get('hora_entrega', '23:59:00')
        ponderacion = float(request.POST.get('ponderacion', 0))
        puntaje_maximo = float(request.POST.get('puntaje_maximo', 5))
        permite_entrega_tardia = request.POST.get('permite_entrega_tardia') == 'on'
        penalizacion_tardia = float(request.POST.get('penalizacion_tardia', 0))
        archivo = request.FILES.get('archivo')
        
        actividad = Actividad.objects.create(
            curso=curso,
            titulo=titulo,
            descripcion=descripcion,
            tipo=tipo,
            fecha_entrega=fecha_entrega,
            hora_entrega=hora_entrega,
            ponderacion=ponderacion,
            puntaje_maximo=puntaje_maximo,
            permite_entrega_tardia=permite_entrega_tardia,
            penalizacion_tardia=penalizacion_tardia,
            archivo=archivo,
            activa=True
        )
        
        messages.success(request, f'Actividad "{titulo}" creada exitosamente.')
        return redirect('detalle_curso_docente', curso_id=curso_id)
    
    return redirect('detalle_curso_docente', curso_id=curso_id)

@login_required
@role_required('docente')
def crear_examen(request, curso_id):
    """Crea un nuevo examen en el curso"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    
    if request.method == 'POST':
        titulo = request.POST.get('titulo')
        descripcion = request.POST.get('descripcion')
        tipo_examen = request.POST.get('tipo_examen')
        fecha_inicio = request.POST.get('fecha_inicio')
        fecha_fin = request.POST.get('fecha_fin')
        duracion_minutos = int(request.POST.get('duracion_minutos') or 0)
        intentos_permitidos = int(request.POST.get('intentos_permitidos', 1))
        requiere_camara = request.POST.get('requiere_camara') == 'on'
        permite_regresar = request.POST.get('permite_regresar') == 'on'
        mostrar_resultados = request.POST.get('mostrar_resultados') == 'on'
        ponderacion_curso = float(request.POST.get('ponderacion_curso') or 0)
        nota_minima_aprobacion = float(request.POST.get('nota_minima_aprobacion', 3))
        
        examen = Examen.objects.create(
            curso=curso,
            titulo=titulo,
            descripcion=descripcion,
            tipo_examen=tipo_examen,
            fecha_inicio=timezone.make_aware(datetime.fromisoformat(fecha_inicio)),
            fecha_fin=timezone.make_aware(datetime.fromisoformat(fecha_fin)),
            duracion_minutos=duracion_minutos,
            intentos_permitidos=intentos_permitidos,
            requiere_camara=requiere_camara,
            permite_regresar=permite_regresar,
            mostrar_resultados=mostrar_resultados,
            ponderacion_curso=ponderacion_curso,
            nota_minima_aprobacion=nota_minima_aprobacion,
            creado_por=request.user,
            estado='borrador'
        )
        
        messages.success(request, f'Examen "{titulo}" creado exitosamente. Ahora puedes agregar preguntas.')
        return redirect('detalle_examen', examen_id=examen.id)
    
    return redirect('detalle_curso_docente', curso_id=curso_id)

@login_required
@role_required('docente')
def subir_recurso(request, curso_id):
    """Sube un recurso didáctico al curso"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    
    if request.method == 'POST':
        titulo = request.POST.get('titulo')
        descripcion = request.POST.get('descripcion')
        tipo = request.POST.get('tipo')
        orden = int(request.POST.get('orden', 0))
        activo = request.POST.get('activo') == 'on'
        archivo = request.FILES.get('archivo')
        url_externa = request.POST.get('url_externa')
        
        material = MaterialDidactico.objects.create(
            curso=curso,
            titulo=titulo,
            descripcion=descripcion,
            tipo=tipo,
            orden=orden,
            activo=activo,
            archivo=archivo if tipo != 'enlace' else None,
            url_externa=url_externa if tipo == 'enlace' else None
        )
        
        messages.success(request, f'Recurso "{titulo}" subido exitosamente.')
        return redirect('detalle_curso_docente', curso_id=curso_id)
    
    return redirect('detalle_curso_docente', curso_id=curso_id)

@login_required
@role_required('docente')
def detalle_examen(request, examen_id):
    """Detalle del examen con opción de agregar preguntas"""
    examen = get_object_or_404(Examen, id=examen_id, creado_por=request.user)
    preguntas = examen.preguntas.all().order_by('orden')
    
    context = {
        'examen': examen,
        'preguntas': preguntas,
        'total_preguntas': preguntas.count(),
    }
    return render(request, 'docentes/detalle_examen.html', context)


# ===== RECURSOS DEL CURSO =====

@login_required
@role_required('docente')
def crear_recurso_curso(request, curso_id):
    """Crea un nuevo recurso (material didáctico) en el curso"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    
    if request.method == 'POST':
        titulo = request.POST.get('titulo', '').strip()
        descripcion = request.POST.get('descripcion', '').strip()
        tipo = request.POST.get('tipo', 'documento')
        archivo = request.FILES.get('archivo')
        url_externa = request.POST.get('url_externa', '').strip()
        orden = int(request.POST.get('orden', 0))
        activo = request.POST.get('activo') == 'on'
        
        # Validaciones
        if not titulo:
            return JsonResponse({'success': False, 'message': 'El título es obligatorio'})
        
        # Si es enlace, debe tener URL
        if tipo == 'enlace' and not url_externa:
            return JsonResponse({'success': False, 'message': 'Debe proporcionar una URL para este recurso'})
        
        try:
            material = MaterialDidactico.objects.create(
                curso=curso,
                titulo=titulo,
                descripcion=descripcion,
                tipo=tipo,
                archivo=archivo if tipo != 'enlace' else None,
                url_externa=url_externa if tipo == 'enlace' else None,
                orden=orden,
                activo=activo
            )
            return JsonResponse({
                'success': True,
                'message': f'Recurso "{titulo}" creado exitosamente',
                'id': material.id
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Error: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Método no permitido'})


@login_required
@role_required('docente')
def editar_recurso_curso(request, curso_id, material_id):
    """Edita un recurso del curso"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    material = get_object_or_404(MaterialDidactico, id=material_id, curso=curso)
    
    if request.method == 'POST':
        material.titulo = request.POST.get('titulo', material.titulo).strip()
        material.descripcion = request.POST.get('descripcion', material.descripcion).strip()
        material.tipo = request.POST.get('tipo', material.tipo)
        material.orden = int(request.POST.get('orden', material.orden))
        material.activo = request.POST.get('activo') == 'on'
        
        if material.tipo == 'enlace':
            material.url_externa = request.POST.get('url_externa', material.url_externa).strip()
        
        if request.FILES.get('archivo'):
            material.archivo = request.FILES.get('archivo')
        
        try:
            material.save()
            return JsonResponse({
                'success': True,
                'message': 'Recurso actualizado exitosamente'
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Error: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Método no permitido'})


@login_required
@role_required('docente')
def eliminar_recurso_curso(request, curso_id, material_id):
    """Elimina un recurso del curso"""
    curso = get_object_or_404(Curso, id=curso_id, docente=request.user)
    material = get_object_or_404(MaterialDidactico, id=material_id, curso=curso)
    
    if request.method == 'POST':
        titulo = material.titulo
        material.delete()
        return JsonResponse({
            'success': True,
            'message': f'Recurso "{titulo}" eliminado exitosamente'
        })
    
    return JsonResponse({'success': False, 'message': 'Método no permitido'})


@login_required
@role_required('docente')
def publicar_examen(request, examen_id):
    """Publica un examen para que los estudiantes puedan acceder"""
    from django.utils import timezone
    from kenturapp.models import PreguntaExamen, OpcionRespuesta
    
    examen = get_object_or_404(Examen, id=examen_id, creado_por=request.user)
    
    # Verificar que tenga al menos una pregunta (de banco o directas)
    total_preguntas_directas = examen.preguntas.count()
    total_preguntas_banco = examen.preguntas_banco.count()
    total_preguntas = total_preguntas_directas + total_preguntas_banco
    
    if total_preguntas == 0:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': 'El examen debe tener al menos una pregunta antes de publicarlo'
            })
        messages.error(request, 'El examen debe tener al menos una pregunta antes de publicarlo')
        return redirect('editar_examen', examen_id=examen_id)
    
    # Si hay preguntas del banco que no han sido convertidas a PreguntaExamen, hacerlo ahora
    if total_preguntas_banco > 0 and total_preguntas_directas == 0:
        # Convertir preguntas del banco a preguntas del examen
        epb_queryset = examen.preguntas_banco.all().order_by('orden')
        
        for epb in epb_queryset:
            pregunta_banco = epb.pregunta_banco
            
            # Crear PreguntaExamen basada en BancoPreguntas
            pregunta_examen, created = PreguntaExamen.objects.get_or_create(
                examen=examen,
                orden=epb.orden,
                pregunta_banco=pregunta_banco,
                defaults={
                    'titulo': pregunta_banco.titulo,
                    'descripcion': pregunta_banco.descripcion,
                    'tipo_pregunta': pregunta_banco.tipo_pregunta,
                    'puntaje': epb.puntaje_asignado or pregunta_banco.puntaje_sugerido or 1.0,
                    'es_del_banco': True,
                }
            )
            
            # Copiar opciones si no existen
            if created and pregunta_banco.tipo_pregunta in ['seleccion_simple', 'seleccion_extendida']:
                opciones_banco = pregunta_banco.opciones_seleccion.all()
                for opcion_banco in opciones_banco:
                    OpcionRespuesta.objects.get_or_create(
                        pregunta=pregunta_examen,
                        orden=opcion_banco.orden,
                        defaults={
                            'texto': opcion_banco.texto,
                            'es_correcta': opcion_banco.es_correcta,
                        }
                    )
    
    # Recalcular puntaje total
    examen.calcular_puntaje_total()
    
    # Cambiar estado a publicado
    examen.estado = 'publicado'
    examen.fecha_publicacion = timezone.now()
    examen.activo = True
    examen.save()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': f'¡Examen "{examen.titulo}" publicado exitosamente!'
        })
    
    messages.success(request, f'¡Examen "{examen.titulo}" publicado exitosamente!')
    return redirect('editar_examen', examen_id=examen_id)


@login_required
@role_required('docente')
def pausar_examen(request, examen_id):
    """Pausa un examen (los estudiantes no pueden acceder temporalmente)"""
    examen = get_object_or_404(Examen, id=examen_id, creado_por=request.user)
    
    # Cambiar estado a borrador (pausa)
    estado_anterior = examen.estado
    examen.estado = 'borrador'
    examen.activo = False
    examen.save()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': f'¡Examen "{examen.titulo}" pausado! Los estudiantes no pueden acceder por ahora.',
            'nuevo_estado': examen.get_estado_display(),
        })
    
    messages.success(request, f'¡Examen pausado! Los estudiantes no pueden acceder por ahora.')
    return redirect('editar_examen', examen_id=examen_id)


@login_required
@role_required('docente')
def bloquear_examen(request, examen_id):
    """Bloquea un examen (cierra el acceso permanentemente)"""
    examen = get_object_or_404(Examen, id=examen_id, creado_por=request.user)
    
    # Cambiar estado a cerrado
    examen.estado = 'cerrado'
    examen.activo = False
    examen.save()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': f'¡Examen "{examen.titulo}" bloqueado! Los estudiantes no pueden acceder.',
            'nuevo_estado': examen.get_estado_display(),
        })
    
    messages.success(request, f'¡Examen bloqueado! Los estudiantes no pueden acceder.')
    return redirect('editar_examen', examen_id=examen_id)