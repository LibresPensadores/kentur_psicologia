from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from kenturapp.decorators import role_required
from kenturapp.models import CustomUser, Curso, CreditoEducativo, Investigacion, Herramienta, Alianza  # 🔧 AGREGAR IMPORTS
from django.db.models import Q, Count

# ===== GESTION DE USUARIOS =====

def list_users(request):
    """Lista todos los usuarios del sistema organizados por rol"""
    
    # Obtener todos los usuarios excluyendo superusuarios
    todos_usuarios = CustomUser.objects.exclude(is_superuser=True).select_related().order_by('-date_joined')
    
    # Filtrar por cada rol
    docentes = todos_usuarios.filter(rol='docente')
    estudiantes = todos_usuarios.filter(rol='estudiante')
    aliados = todos_usuarios.filter(rol='aliado')
    clientes = todos_usuarios.filter(rol='cliente')
    admins = todos_usuarios.filter(rol='admin')
    
    # Contar usuarios activos
    activos_count = todos_usuarios.filter(is_active=True).count()
    
    context = {
        'usuarios': todos_usuarios,
        'docentes': docentes,
        'estudiantes': estudiantes,
        'aliados': aliados,
        'clientes': clientes,
        'admins': admins,
        'docentes_count': docentes.count(),
        'estudiantes_count': estudiantes.count(),
        'aliados_count': aliados.count(),
        'clientes_count': clientes.count(),
        'admins_count': admins.count(),
        'activos_count': activos_count,
    }
    
    return render(request, 'admin/register_user.html', context)



def register_user(request):
    """Registrar nuevo usuario desde admin"""
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        nombres = request.POST.get('nombres', '').strip()
        apellidos = request.POST.get('apellidos', '').strip()
        rol = request.POST.get('rol', '').strip()
        password = request.POST.get('password', '').strip()
        is_active = request.POST.get('is_active') == 'on'
        
        # Validaciones
        if not all([email, nombres, apellidos, rol, password]):
            messages.error(request, 'Todos los campos son obligatorios.')
            return redirect('list_users')
        
        # Verificar si el email ya existe
        if CustomUser.objects.filter(email=email).exists():
            messages.error(request, f'El correo {email} ya esta registrado.')
            return redirect('list_users')
        
        # Validar rol
        valid_roles = [choice[0] for choice in CustomUser.ROLE_CHOICES]
        if rol not in valid_roles:
            messages.error(request, 'Rol invalido seleccionado.')
            return redirect('list_users')
        
        # Validar longitud de contraseña
        if len(password) < 6:
            messages.error(request, 'La contraseña debe tener al menos 6 caracteres.')
            return redirect('list_users')
        
        # Validar nombres y apellidos (solo letras)
        if not nombres.replace(' ', '').isalpha() or not apellidos.replace(' ', '').isalpha():
            messages.error(request, 'Nombres y apellidos solo deben contener letras.')
            return redirect('list_users')
        
        try:
            # Crear usuario
            user = CustomUser.objects.create_user(
                email=email,
                nombres=nombres.title(),
                apellidos=apellidos.title(),
                rol=rol,
                password=password
            )
            user.is_active = is_active
            user.save()
            
            # Mensaje de exito
            rol_nombre = dict(CustomUser.ROLE_CHOICES)[rol]
            estado = "activo" if is_active else "inactivo"
            
            messages.success(
                request, 
                f'Usuario {nombres} {apellidos} creado exitosamente como {rol_nombre} ({estado}).'
            )
            
        except Exception as e:
            messages.error(request, f'Error al crear usuario: {str(e)}')
        
        return redirect('list_users')
    
    # Si es GET, redirigir a la lista
    return redirect('list_users')


@login_required
@role_required('admin')
def edit_user(request, user_id):
    """Editar usuario existente - Funcionalidad proxima"""
    messages.info(request, 'Funcionalidad de edicion en desarrollo.')
    return redirect('list_users')


@login_required
@role_required('admin')
def delete_user(request, user_id):
    """Eliminar usuario - Funcionalidad proxima"""
    messages.info(request, 'Funcionalidad de eliminacion en desarrollo.')
    return redirect('list_users')


@login_required
@role_required('admin')
def toggle_user_status(request, user_id):
    """Activar/Desactivar usuario - Funcionalidad proxima"""
    messages.info(request, 'Funcionalidad de cambio de estado en desarrollo.')
    return redirect('list_users')


# ===== GESTION DE CURSOS =====
@login_required
@role_required('admin')
def list_courses(request):
    """Lista todos los cursos del sistema"""
    search_query = request.GET.get('search', '')
    
    cursos = Curso.objects.select_related('docente').all()
    
    if search_query:
        cursos = cursos.filter(
            Q(nombre__icontains=search_query) |
            Q(codigo__icontains=search_query) |
            Q(docente__nombres__icontains=search_query) |
            Q(docente__apellidos__icontains=search_query)
        )
    
    cursos = cursos.order_by('-fecha_creacion')
    
    context = {
        'cursos': cursos,
        'search_query': search_query,
        'total_cursos': cursos.count(),
    }
    
    return render(request, 'admin/list_courses.html', context)


# ===== ESTADISTICAS =====
@login_required
@role_required('admin')
def admin_stats(request):
    """Estadisticas del sistema"""
    total_usuarios = CustomUser.objects.exclude(is_superuser=True).count()
    usuarios_activos = CustomUser.objects.filter(is_active=True).exclude(is_superuser=True).count()
    total_cursos = Curso.objects.count()
    cursos_activos = Curso.objects.filter(activo=True).count()
    
    # Conteo por roles
    roles_count = {}
    for role_code, role_name in CustomUser.ROLE_CHOICES:
        count = CustomUser.objects.filter(rol=role_code).count()
        roles_count[role_name] = count
    
    context = {
        'total_usuarios': total_usuarios,
        'usuarios_activos': usuarios_activos,
        'total_cursos': total_cursos,
        'cursos_activos': cursos_activos,
        'roles_count': roles_count,
    }
    
    return render(request, 'admin/stats.html', context)


# ===== LISTAS ADMINISTRATIVAS =====
@login_required
@role_required('admin')
def list_credits(request):
    """Lista todos los créditos educativos del sistema"""
    # 🔧 AHORA FUNCIONA PORQUE YA IMPORTAMOS CreditoEducativo
    creditos = CreditoEducativo.objects.select_related('usuario').all()
    
    # Agregar filtros básicos
    search = request.GET.get('search', '')
    estado_filter = request.GET.get('estado', '')
    
    if search:
        creditos = creditos.filter(
            Q(usuario__nombres__icontains=search) |
            Q(usuario__apellidos__icontains=search) |
            Q(usuario__email__icontains=search)
        )
    
    if estado_filter:
        creditos = creditos.filter(estado=estado_filter)
    
    creditos = creditos.order_by('-fecha_solicitud')
    
    # Estadísticas básicas
    stats = {
        'total_creditos': CreditoEducativo.objects.count(),
        'solicitados': CreditoEducativo.objects.filter(estado='solicitado').count(),
        'aprobados': CreditoEducativo.objects.filter(estado='aprobado').count(),
        'rechazados': CreditoEducativo.objects.filter(estado='rechazado').count(),
    }
    
    context = {
        'creditos': creditos,
        'stats': stats,
        'search': search,
        'estado_filter': estado_filter,
    }
    
    return render(request, 'admin/list_credits.html', context)

@login_required
@role_required('admin')
def list_investigations(request):
    """Lista todas las investigaciones del sistema"""
    # 🔧 YA NO NECESITA IMPORT LOCAL PORQUE ESTÁ EN LA LÍNEA 6
    investigaciones = Investigacion.objects.select_related('autor').all()
    
    # Filtros básicos
    search = request.GET.get('search', '')
    status = request.GET.get('status', '')  # 🔧 CAMBIAR nombre de variable
    
    if search:
        investigaciones = investigaciones.filter(
            Q(titulo__icontains=search) |
            Q(resumen__icontains=search) |
            Q(autor__nombres__icontains=search)
        )
    
    # 🔧 AGREGAR filtro por estado
    if status == 'published':
        investigaciones = investigaciones.filter(publicada=True)
    elif status == 'draft':
        investigaciones = investigaciones.filter(publicada=False)
    
    investigaciones = investigaciones.order_by('-id')
    
    # 🔧 AGREGAR estadísticas correctas
    stats = {
        'total_investigations': Investigacion.objects.count(),
        'published_investigations': Investigacion.objects.filter(publicada=True).count(),
        'draft_investigations': Investigacion.objects.filter(publicada=False).count(),
    }
    
    context = {
        'investigaciones': investigaciones,
        'total_investigaciones': investigaciones.count(),
        'stats': stats,  # 🔧 AGREGAR stats
        'search': search,
        'status_filter': status,  # 🔧 CAMBIAR nombre de variable
    }
    
    
    return render(request, 'admin/list_investigations.html', context)


@login_required
@role_required('admin')
def list_tools(request):
    """Lista todas las herramientas del sistema"""
    # 🔧 YA NO NECESITA IMPORT LOCAL
    herramientas = Herramienta.objects.all()
    
    # Filtros básicos
    search = request.GET.get('search', '')
    tipo_filter = request.GET.get('tipo', '')
    
    if search:
        herramientas = herramientas.filter(
            Q(nombre__icontains=search) |
            Q(descripcion__icontains=search)
        )
    
    if tipo_filter:
        herramientas = herramientas.filter(tipo=tipo_filter)
    
    herramientas = herramientas.order_by('nombre')
    
    context = {
        'herramientas': herramientas,
        'total_herramientas': herramientas.count(),
        'search': search,
        'tipo_filter': tipo_filter,
    }
    
    return render(request, 'admin/list_tools.html', context)

@login_required
@role_required('admin')
def list_alliances(request):
    """Lista todas las alianzas del sistema"""
    # 🔧 YA NO NECESITA IMPORT LOCAL
    alianzas = Alianza.objects.all()
    
    # Filtros básicos
    search = request.GET.get('search', '')
    
    if search:
        alianzas = alianzas.filter(
            Q(institucion__icontains=search) |
            Q(descripcion__icontains=search)
        )
    
    alianzas = alianzas.order_by('-fecha_inicio')
    
    context = {
        'alianzas': alianzas,
        'total_alianzas': alianzas.count(),
        'search': search,
    }
    
    return render(request, 'admin/list_alliances.html', context)