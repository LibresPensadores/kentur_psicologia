from django.http import HttpResponse

def lista_investigaciones(request):
    """Devuelve una lista de investigaciones registradas."""
    return HttpResponse("Lista de investigaciones")

def lista_herramientas(request):
    """Devuelve una lista de herramientas disponibles."""
    return HttpResponse("Lista de herramientas")

def lista_alianzas(request):
    """Devuelve una lista de alianzas institucionales."""
    return HttpResponse("Lista de alianzas")

def lista_reportes(request):
    """Devuelve una lista de reportes generados por los usuarios."""
    return HttpResponse("Lista de reportes")