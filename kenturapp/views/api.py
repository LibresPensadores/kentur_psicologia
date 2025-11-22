from django.http import JsonResponse

def api_usuarios(request):
    """Endpoint API: Devuelve usuarios en formato JSON."""
    return JsonResponse({"usuarios": []})

def api_cursos(request):
    """Endpoint API: Devuelve cursos en formato JSON."""
    return JsonResponse({"cursos": []})

def api_creditos(request):
    """Endpoint API: Devuelve créditos educativos en formato JSON."""
    return JsonResponse({"creditos": []})

def api_estado_cuenta(request):
    """Endpoint API: Devuelve el estado de cuenta del usuario en formato JSON."""
    return JsonResponse({"estado_cuenta": {}})