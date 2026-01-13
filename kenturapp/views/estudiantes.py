from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from kenturapp.decorators import role_required
from kenturapp.models import (
    Curso, Actividad, CreditoEducativo, 
    Herramienta, Investigacion, Alianza, CodigoInscripcion, Inscripcion,
    Examen, ExamenPreguntaBanco, RespuestaEstudiante
)
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
import json

# ===== CURSOS =====

@login_required
@role_required('estudiante')
def lista_cursos(request):
    """
    Lista todos los cursos disponibles para el estudiante con filtros
    SOLO muestra cursos en los que NO está inscrito
    """
    # Obtener cursos en los que el estudiante NO está inscrito
    cursos_inscritos = Inscripcion.objects.filter(
        estudiante=request.user,
        estado__in=['activa', 'completada', 'pendiente', 'aprobada']
    ).values_list('curso_id', flat=True)
    
    # Filtrar cursos disponibles (los que no están inscritos)
    cursos = Curso.objects.exclude(
        id__in=cursos_inscritos
    ).select_related('docente').order_by('-id')
    
    # Obtener docentes únicos para el filtro
    docentes_unicos = cursos.filter(
        docente__isnull=False
    ).values_list('docente__nombres', 'docente__apellidos').distinct()
    
    docentes_nombres = [
        f"{d[0]} {d[1]}".strip() for d in docentes_unicos if d[0] or d[1]
    ]
    docentes_nombres = sorted(list(set(docentes_nombres)))
    
    context = {
        'cursos': cursos,
        'total_cursos': cursos.count(),
        'docentes_unicos': docentes_nombres,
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


@login_required
@role_required('estudiante')
@require_http_methods(["POST"])
def inscribirse_curso(request, curso_id):
    """
    Procesa la inscripción del estudiante a un curso usando código de inscripción
    """
    try:
        # Log para debug
        print(f"\n=== DEBUG inscribirse_curso ===")
        print(f"Método: {request.method}")
        print(f"Content-Type: {request.content_type}")
        print(f"Curso ID: {curso_id}")
        print(f"Usuario: {request.user.email}")
        
        # Procesar JSON
        data = json.loads(request.body)
        codigo_inscripcion = data.get('codigo_inscripcion', '').strip().upper()
        
        print(f"Código recibido: {codigo_inscripcion}")
        print(f"Longitud código: {len(codigo_inscripcion)}")
        
        # Validar que se proporcionó el código
        if not codigo_inscripcion:
            print("ERROR: Código vacío")
            return JsonResponse({
                'success': False,
                'message': 'Por favor ingresa el código de inscripción'
            }, status=400)
        
        # Obtener el curso
        curso = get_object_or_404(Curso, id=curso_id)
        print(f"Curso encontrado: {curso.nombre} (ID: {curso.id})")
        
        # Buscar el código de inscripción
        print(f"\nBuscando código: codigo={codigo_inscripcion}, curso={curso.id}, estado=activo")
        
        # Ver todos los códigos del curso
        todos_codigos = CodigoInscripcion.objects.filter(curso=curso)
        print(f"Total códigos en este curso: {todos_codigos.count()}")
        
        codigos_activos = CodigoInscripcion.objects.filter(curso=curso, estado='activo')
        print(f"Códigos activos en este curso: {codigos_activos.count()}")
        
        if codigos_activos.exists():
            print(f"Primeros 3 códigos activos: {[c.codigo for c in codigos_activos[:3]]}")
        
        codigo_obj = CodigoInscripcion.objects.filter(
            codigo=codigo_inscripcion,
            curso=curso,
            estado='activo'
        ).first()
        
        if not codigo_obj:
            print(f"ERROR: Código no encontrado o no está activo")
            
            # Buscar el código en cualquier estado para debugging
            codigo_cualquier_estado = CodigoInscripcion.objects.filter(
                codigo=codigo_inscripcion
            ).first()
            
            if codigo_cualquier_estado:
                print(f"  - Código encontrado pero: curso={codigo_cualquier_estado.curso.id}, estado={codigo_cualquier_estado.estado}")
            else:
                print(f"  - Código no existe en la BD")
            
            return JsonResponse({
                'success': False,
                'message': 'El código de inscripción no es válido o no corresponde a este curso'
            }, status=400)
        
        print(f"Código válido encontrado: {codigo_obj.codigo}, estado: {codigo_obj.estado}")
        
        # Verificar vencimiento
        if codigo_obj.fecha_vencimiento and codigo_obj.fecha_vencimiento < timezone.now():
            print(f"ERROR: Código vencido. Vencimiento: {codigo_obj.fecha_vencimiento}")
            return JsonResponse({
                'success': False,
                'message': 'El código de inscripción ha vencido'
            }, status=400)
        
        print(f"Código no vencido (vencimiento: {codigo_obj.fecha_vencimiento})")
        
        # Verificar si el estudiante ya está inscrito
        inscripcion_existente = Inscripcion.objects.filter(
            curso=curso,
            estudiante=request.user
        ).exists()
        
        if inscripcion_existente:
            print(f"ERROR: Estudiante ya inscrito en este curso")
            return JsonResponse({
                'success': False,
                'message': 'Ya estás inscrito en este curso'
            }, status=400)
        
        print(f"Estudiante no está inscrito previamente")
        
        # Crear la inscripción
        inscripcion = Inscripcion.objects.create(
            curso=curso,
            estudiante=request.user,
            estado='activa',
            codigo_inscripcion=codigo_obj,
            fecha_inscripcion=timezone.now()
        )
        print(f"Inscripción creada: ID={inscripcion.id}, estado=activo")
        
        # Actualizar el código de inscripción
        codigo_obj.estado = 'usado'
        codigo_obj.fecha_uso = timezone.now()
        codigo_obj.estudiante = request.user
        codigo_obj.save()
        print(f"Código actualizado a estado 'usado'")
        
        print(f"=== FIN DEBUG - ÉXITO ===\n")
        
        return JsonResponse({
            'success': True,
            'message': f'¡Inscripción exitosa en {curso.nombre}!'
        })
    
    except json.JSONDecodeError as e:
        print(f"ERROR JSON: {e}")
        return JsonResponse({
            'success': False,
            'message': 'Error procesando la solicitud'
        }, status=400)
    except Exception as e:
        print(f"ERROR general: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'message': 'Error al procesar la inscripción. Intenta de nuevo.'
        }, status=500)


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


# ===== CURSO ABIERTO =====

@login_required
@role_required('estudiante')
def curso_abierto(request, curso_id):
    """
    Vista del curso abierto para estudiantes inscritos
    Muestra actividades, recursos y contenido del curso
    """
    # Obtener el curso
    curso = get_object_or_404(Curso, id=curso_id)
    
    # Verificar que el estudiante esté inscrito
    inscripcion = Inscripcion.objects.filter(
        estudiante=request.user,
        curso=curso,
        estado__in=['activa', 'completada', 'pendiente', 'aprobada']
    ).first()
    
    if not inscripcion:
        messages.error(request, 'No estás inscrito en este curso')
        return redirect('lista_cursos')
    
    # Obtener actividades del curso (activas e inactivas)
    actividades = Actividad.objects.filter(
        curso=curso
    ).order_by('-fecha_entrega')
    
    # Obtener recursos del curso
    from kenturapp.models import MaterialDidactico
    recursos = MaterialDidactico.objects.filter(curso=curso).order_by('-fecha_subida')
    
    # Obtener exámenes del curso (publicados)
    from kenturapp.models import Examen
    examenes = Examen.objects.filter(
        curso=curso,
        estado__in=['publicado', 'activo']
    ).order_by('fecha_inicio')
    
    context = {
        'curso': curso,
        'actividades': actividades,
        'recursos': recursos,
        'examenes': examenes,
        'inscripcion': inscripcion,
    }
    return render(request, 'estudiante/cursos/curso_abierto.html', context)


# ===== ENTREGAR ACTIVIDAD =====

@login_required
@role_required('estudiante')
def entregar_actividad(request, actividad_id):
    """
    Vista para entregar una actividad
    """
    from kenturapp.models import EntregaActividad
    
    # Obtener la actividad
    actividad = get_object_or_404(Actividad, id=actividad_id)
    
    # Verificar que el estudiante esté inscrito en el curso
    inscripcion = Inscripcion.objects.filter(
        estudiante=request.user,
        curso=actividad.curso,
        estado__in=['activa', 'completada', 'pendiente', 'aprobada']
    ).first()
    
    if not inscripcion:
        messages.error(request, 'No estás inscrito en este curso')
        return redirect('lista_cursos')
    
    # Verificar que la actividad esté abierta
    if not actividad.activa:
        messages.error(request, 'Esta actividad no está disponible')
        return redirect('curso_abierto', curso_id=actividad.curso.id)
    
    # Verificar que no haya vencido
    if actividad.fecha_entrega and actividad.fecha_entrega < timezone.now().date():
        messages.warning(request, 'Esta actividad ha vencido')
        return redirect('curso_abierto', curso_id=actividad.curso.id)
    
    # Obtener entrega existente (si existe)
    entrega = EntregaActividad.objects.filter(
        actividad=actividad,
        estudiante=request.user
    ).first()
    
    if request.method == 'POST':
        contenido = request.POST.get('contenido', '').strip()
        
        if not contenido:
            messages.error(request, 'Debes escribir contenido para entregar la actividad')
            return redirect('entregar_actividad', actividad_id=actividad.id)
        
        if entrega:
            # Actualizar entrega existente
            entrega.contenido = contenido
            entrega.fecha_entrega = timezone.now()
            entrega.estado = 'enviada'
            entrega.save()
            messages.success(request, 'Actividad actualizada exitosamente')
        else:
            # Crear nueva entrega
            entrega = EntregaActividad.objects.create(
                actividad=actividad,
                estudiante=request.user,
                contenido=contenido,
                fecha_entrega=timezone.now(),
                estado='enviada'
            )
            messages.success(request, '¡Actividad entregada exitosamente!')
        
        return redirect('curso_abierto', curso_id=actividad.curso.id)
    
    context = {
        'actividad': actividad,
        'entrega': entrega,
        'puede_entregar': True,
    }
    return render(request, 'estudiante/cursos/entregar_actividad.html', context)


# ===== PRESENTAR EXAMEN =====

@login_required
@role_required('estudiante')
def presentar_examen(request, examen_id):
    """
    Vista para que el estudiante presente un examen
    Muestra las preguntas del examen y permite responder
    """
    from kenturapp.models import IntentoExamen, PreguntaExamen, ExamenPreguntaBanco
    
    # Obtener el examen
    examen = get_object_or_404(Examen, id=examen_id)
    
    # Verificar que el examen esté publicado
    if examen.estado not in ['publicado', 'activo']:
        messages.error(request, 'Este examen no está disponible para presentar')
        return redirect('lista_cursos')
    
    # Obtener el curso del examen
    curso = examen.curso
    
    # Verificar que el estudiante esté inscrito en el curso
    inscripcion = Inscripcion.objects.filter(
        estudiante=request.user,
        curso=curso,
        estado__in=['activa', 'completada', 'pendiente', 'aprobada']
    ).first()
    
    if not inscripcion:
        messages.error(request, 'No estás inscrito en este curso')
        return redirect('lista_cursos')
    
    # Obtener las preguntas directas del examen (PreguntaExamen)
    preguntas = PreguntaExamen.objects.filter(
        examen=examen
    ).order_by('orden')
    
    # NOTA: Las preguntas del banco (ExamenPreguntaBanco) no se cargan aquí
    # porque el sistema frontend está diseñado para PreguntaExamen.
    # Si necesitas preguntas del banco, agrégalas como PreguntaExamen primero.
    
    # Verificar si el estudiante ha agotado sus intentos
    intentos_realizados = IntentoExamen.objects.filter(
        examen=examen,
        estudiante=request.user
    ).count()
    
    if intentos_realizados >= examen.intentos_permitidos:
        messages.warning(request, f'Ya has agotado tus {examen.intentos_permitidos} intento(s) en este examen.')
        return redirect('curso_abierto', curso_id=curso.id)
    
    # Crear un nuevo intento
    numero_intento = intentos_realizados + 1
    intento, created = IntentoExamen.objects.get_or_create(
        examen=examen,
        estudiante=request.user,
        numero_intento=numero_intento,
        defaults={'estado': 'en_progreso'}
    )
    
    context = {
        'examen': examen,
        'curso': curso,
        'preguntas': preguntas,
        'inscripcion': inscripcion,
        'intento': intento,
    }
    
    return render(request, 'estudiante/cursos/presentar_examen.html', context)


@login_required
@role_required('estudiante')
def registrar_respuesta_examen(request, examen_id):
    """
    Registra las respuestas del estudiante al examen
    """
    from kenturapp.models import IntentoExamen, PreguntaExamen
    
    if request.method != 'POST':
        return redirect('presentar_examen', examen_id=examen_id)
    
    # Obtener el examen
    examen = get_object_or_404(Examen, id=examen_id)
    
    # Obtener el curso
    curso = examen.curso
    
    # Verificar inscripción
    inscripcion = Inscripcion.objects.filter(
        estudiante=request.user,
        curso=curso,
        estado__in=['activa', 'completada', 'pendiente', 'aprobada']
    ).first()
    
    if not inscripcion:
        messages.error(request, 'No estás inscrito en este curso')
        return redirect('lista_cursos')
    
    # Obtener el intento activo del estudiante
    intento = IntentoExamen.objects.filter(
        examen=examen,
        estudiante=request.user,
        estado='en_progreso'
    ).order_by('-numero_intento').first()
    
    if not intento:
        messages.error(request, 'No hay un intento activo para este examen')
        return redirect('curso_abierto', curso_id=curso.id)
    
    # Obtener todas las preguntas del examen
    preguntas = PreguntaExamen.objects.filter(examen=examen).order_by('orden')
    
    # Procesar y guardar respuestas
    respuestas_guardadas = 0
    for pregunta in preguntas:
        respuesta_texto = request.POST.get(f'pregunta_{pregunta.id}', '').strip()
        
        if respuesta_texto:  # Solo guardar si hay respuesta
            # Crear o actualizar respuesta
            respuesta, created = RespuestaEstudiante.objects.update_or_create(
                intento=intento,
                pregunta=pregunta,
                defaults={
                    'respuesta_texto': respuesta_texto,
                    'fecha_respuesta': timezone.now(),
                }
            )
            respuestas_guardadas += 1
    
    # Finalizar el intento
    intento.finalizar_intento()
    
    # Mensaje de éxito
    messages.success(request, f'¡Examen enviado exitosamente! {respuestas_guardadas} respuesta(s) registrada(s).')
    
    # Redirigir al curso
    return redirect('curso_abierto', curso_id=curso.id)