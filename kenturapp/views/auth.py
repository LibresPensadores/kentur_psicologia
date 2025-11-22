from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.db import transaction
from kenturapp.models import CustomUser
import logging

logger = logging.getLogger(__name__)

# ===== PAGINA DE INICIO (PUBLICA) =====

def home_view(request):
    """
    Pagina de inicio publica del sitio
    Si el usuario esta autenticado, redirige a su dashboard
    """
    if request.user.is_authenticated:
        # Redirigir segun el rol del usuario
        role_redirects = {
            'admin': 'dashboard_admin',
            'docente': 'dashboard_docente', 
            'estudiante': 'dashboard_estudiante',
            'aliado': 'dashboard_aliado',
            'cliente': 'dashboard_cliente_credito',
        }
        redirect_url = role_redirects.get(request.user.rol, 'dashboard_estudiante')
        return redirect(redirect_url)
    
    return render(request, 'index_templates/index.html')


# ===== LOGIN =====

def login_view(request):
    """
    Login para cualquier tipo de usuario
    """
    # Si ya esta autenticado, redirigir a su dashboard
    if request.user.is_authenticated:
        role_redirects = {
            'admin': 'dashboard_admin',
            'docente': 'dashboard_docente',
            'estudiante': 'dashboard_estudiante', 
            'aliado': 'dashboard_aliado',
            'cliente': 'dashboard_cliente_credito',
        }
        return redirect(role_redirects.get(request.user.rol, 'home_view'))
    
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        
        # Validaciones basicas
        if not email or not password:
            messages.warning(request, "Por favor ingresa tu correo y contraseña")
            return render(request, "auth/login.html")
        
        # Autenticar usuario
        user = authenticate(request, email=email, password=password)
        
        if user is not None:
            if not user.is_active:
                messages.error(request, "Tu cuenta está desactivada. Contacta al administrador.")
                return render(request, "auth/login.html")
            
            login(request, user)
            
            # Redireccionar segun el rol
            role_redirects = {
                'admin': 'dashboard_admin',
                'docente': 'dashboard_docente',
                'estudiante': 'dashboard_estudiante',
                'aliado': 'dashboard_aliado',
                'cliente': 'dashboard_cliente_credito',
            }
            
            redirect_url = role_redirects.get(user.rol, 'dashboard_estudiante')
            
            # Mensaje de bienvenida
            messages.success(
                request, 
                f'¡Bienvenido de nuevo, {user.nombres} {user.apellidos}!'
            )
            
            logger.info(f"Usuario {user.email} ({user.rol}) inició sesión exitosamente")
            return redirect(redirect_url)
        else:
            # Verificar si el usuario existe
            if CustomUser.objects.filter(email=email).exists():
                messages.error(request, "Contraseña incorrecta. Intenta nuevamente.")
                logger.warning(f"Intento de login fallido para {email}: contraseña incorrecta")
            else:
                messages.error(request, "No existe una cuenta con este correo electrónico.")
                logger.warning(f"Intento de login fallido para {email}: usuario no existe")
    
    return render(request, "auth/login.html")


# ===== REGISTRO PUBLICO CON AUTO-LOGIN =====

def registro_view(request):
    """
    Registro para estudiantes y clientes de credito
    Con inicio de sesion automatico tras registro exitoso
    """
    roles_permitidos = [
        ("estudiante", "Estudiante"),
        ("cliente", "Cliente Credito"),
    ]
    
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        nombres = request.POST.get("nombres", "").strip()
        apellidos = request.POST.get("apellidos", "").strip()
        rol = request.POST.get("rol", "").strip()
        password = request.POST.get("password", "")
        password_confirm = request.POST.get("password_confirm", "")
        monto = request.POST.get("monto", "").strip()
        terminos = request.POST.get("terminos")
        
        # Validaciones
        errors = []
        
        if not all([email, nombres, apellidos, rol, password]):
            errors.append("Todos los campos son obligatorios")
        
        if password != password_confirm:
            errors.append("Las contraseñas no coinciden")
        
        if len(password) < 6:
            errors.append("La contraseña debe tener mínimo 6 caracteres")
        
        if rol not in dict(roles_permitidos):
            errors.append("Tipo de cuenta no válido")
        
        if not terminos:
            errors.append("Debes aceptar los términos y condiciones")
        
        # Validaciones específicas para clientes de crédito
        if rol == 'cliente':
            if not monto:
                errors.append("El monto de crédito es obligatorio para clientes")
            else:
                try:
                    monto_num = float(monto)
                    if monto_num < 1000000 or monto_num > 50000000:
                        errors.append("El monto debe estar entre $1,000,000 y $50,000,000")
                except ValueError:
                    errors.append("El monto debe ser un número válido")
        
        # Validación de email único
        if CustomUser.objects.filter(email=email).exists():
            errors.append("Ya existe una cuenta con este correo electrónico")
        
        # Validación de formato de email
        import re
        if not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email):
            errors.append("Ingresa un email válido")
        
        if errors:
            for error in errors:
                messages.error(request, error)
            return render(request, "auth/register.html", {
                "roles": roles_permitidos,
                "form_data": request.POST  # Para mantener los datos en el formulario
            })
        
        # Crear el usuario
        try:
            with transaction.atomic():
                user = CustomUser.objects.create_user(
                    email=email,
                    nombres=nombres,
                    apellidos=apellidos,
                    rol=rol,
                    password=password,
                )
                
                # Si es cliente de crédito, guardar el monto solicitado
                if rol == 'cliente' and monto:
                    # Aquí podrías crear un registro inicial de crédito
                    # user.monto_credito_solicitado = monto_num
                    # user.save()
                    pass
                
                # ✅ AUTO-LOGIN: Iniciar sesión automáticamente
                authenticated_user = authenticate(request, email=email, password=password)
                if authenticated_user:
                    login(request, authenticated_user)
                    
                    # Determinar dashboard según el rol
                    role_redirects = {
                        'estudiante': 'dashboard_estudiante',
                        'cliente': 'dashboard_cliente_credito',
                    }
                    redirect_url = role_redirects.get(rol, 'dashboard_estudiante')
                    
                    # Mensaje de bienvenida personalizado
                    welcome_messages = {
                        'estudiante': f'¡Bienvenido a Kentur, {nombres}! Tu cuenta de estudiante ha sido creada exitosamente.',
                        'cliente': f'¡Bienvenido a Kentur, {nombres}! Tu solicitud de crédito ha sido registrada y será procesada pronto.',
                    }
                    
                    messages.success(request, welcome_messages.get(rol, 'Registro exitoso'))
                    
                    # Log del registro exitoso
                    logger.info(f"Nuevo usuario registrado y logueado: {email} ({rol})")
                    
                    return redirect(redirect_url)
                else:
                    # Si falla el auto-login, redirigir a login manual
                    messages.success(
                        request, 
                        "Registro exitoso. Por favor inicia sesión con tus credenciales."
                    )
                    return redirect("login_view")
                    
        except Exception as e:
            logger.error(f"Error en registro: {str(e)}")
            messages.error(request, f"Error al crear la cuenta: {str(e)}")
    
    return render(request, "auth/register.html", {"roles": roles_permitidos})


# ===== LOGOUT =====

def logout_view(request):
    """
    Cerrar sesion del usuario
    """
    if request.user.is_authenticated:
        nombre = f"{request.user.nombres} {request.user.apellidos}"
        user_email = request.user.email
        logout(request)
        messages.success(request, f"Hasta pronto, {nombre}!")
        logger.info(f"Usuario {user_email} cerró sesión")
    else:
        messages.info(request, "No había una sesión activa")
    
    return redirect("home_view")