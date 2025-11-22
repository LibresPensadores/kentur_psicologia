from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages

def role_required(*allowed_roles):
    """
    Decorador que permite acceso solo a usuarios con roles específicos.
    Soporta múltiples roles.
    
    Uso:
        @role_required('admin')
        @role_required('estudiante', 'docente')
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # Verificar si el usuario está autenticado
            if not request.user.is_authenticated:
                messages.error(request, 'Debes iniciar sesion para acceder a esta pagina')
                return redirect('login_view')
            
            # Verificar si el usuario tiene alguno de los roles permitidos
            if request.user.rol not in allowed_roles:
                messages.error(
                    request, 
                    f'No tienes permisos para acceder a esta pagina. Se requiere rol: {", ".join(allowed_roles)}'
                )
                
                # Redirigir según el rol del usuario
                role_redirects = {
                    'admin': 'dashboard_admin',
                    'docente': 'dashboard_docente',
                    'estudiante': 'dashboard_estudiante',
                    'aliado': 'dashboard_aliado',
                    'cliente_credito': 'dashboard_cliente_credito',
                }
                
                redirect_url = role_redirects.get(request.user.rol, 'home_view')
                return redirect(redirect_url)
            
            return view_func(request, *args, **kwargs)
        
        return _wrapped_view
    
    return decorator


def admin_required(view_func):
    """
    Decorador específico para vistas de administrador.
    Atajo para @role_required('admin')
    """
    return role_required('admin')(view_func)


def permission_required(*permissions):
    """
    Decorador para verificar permisos específicos (futuro uso)
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.error(request, 'Debes iniciar sesion')
                return redirect('login_view')
            
            # Aquí puedes implementar verificación de permisos granulares
            # Por ejemplo, usando un modelo de Permisos
            
            return view_func(request, *args, **kwargs)
        
        return _wrapped_view
    
    return decorator