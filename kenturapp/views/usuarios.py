from django.http import HttpResponse

def lista_usuarios(request):
    """Devuelve una lista de todos los usuarios registrados."""
    return HttpResponse("Lista de usuarios")

def detalle_usuario(request, usuario_id):
    """Devuelve el detalle de un usuario específico por su ID."""
    return HttpResponse("Detalle de usuario")

def crear_usuario(request):
    """Permite crear un nuevo usuario en el sistema."""
    return HttpResponse("Crear usuario")