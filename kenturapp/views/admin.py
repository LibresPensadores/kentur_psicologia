from django.shortcuts import render, redirect
from django.contrib import messages

def admin_register_user(request):
    """Vista para que el administrador registre usuarios especiales."""
    return render(request, "admin/admin_register_user.html")

def admin_users_list(request):
    """Vista para listar usuarios registrados."""
    return render(request, "admin/admin_users_list.html")

def admin_courses_list(request):
    """Vista para listar cursos."""
    return render(request, "admin/admin_courses_list.html")

def admin_credits_list(request):
    """Vista para listar créditos educativos."""
    return render(request, "admin/admin_credits_list.html")

def admin_investigations_list(request):
    """Vista para listar investigaciones."""
    return render(request, "admin/admin_investigations_list.html")

def admin_tools_list(request):
    """Vista para listar herramientas."""
    return render(request, "admin/admin_tools_list.html")

def admin_alliances_list(request):
    """Vista para listar alianzas."""
    return render(request, "admin/admin_alliances_list.html")