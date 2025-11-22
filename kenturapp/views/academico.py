from django.http import HttpResponse

def lista_programas(request):
    """Devuelve una lista de programas de formación disponibles."""
    return HttpResponse("Lista de programas de formación")

def lista_cursos(request):
    """Devuelve una lista de cursos disponibles."""
    return HttpResponse("Lista de cursos")

def lista_actividades(request):
    """Devuelve una lista de actividades académicas."""
    return HttpResponse("Lista de actividades")

def lista_entregas(request):
    """Devuelve una lista de entregas de actividades realizadas por los estudiantes."""
    return HttpResponse("Lista de entregas de actividades")