from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    CustomUser, ProgramaFormacion, Investigacion,
    Herramienta, Alianza, Reporte
)

# --- Configuración personalizada para el modelo de usuario ---
@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ('email', 'nombres', 'apellidos', 'rol', 'is_staff', 'is_active')
    list_filter = ('rol', 'is_staff', 'is_active')
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Información Personal', {'fields': ('nombres', 'apellidos', 'rol')}),
        ('Permisos', {'fields': (
            'is_staff', 'is_active', 'is_superuser',
            'groups', 'user_permissions'
        )}),
        ('Fechas importantes', {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'email', 'nombres', 'apellidos', 'rol',
                'password1', 'password2',
                'is_staff', 'is_active'
            ),
        }),
    )
    
    search_fields = ('email', 'nombres', 'apellidos')
    ordering = ('email',)

# --- Programa de Formación ---
@admin.register(ProgramaFormacion)
class ProgramaFormacionAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'fecha_inicio', 'fecha_fin')
    list_filter = ('fecha_inicio', 'fecha_fin')
    search_fields = ('titulo', 'descripcion')
    filter_horizontal = ('docentes_inscritos',)

# --- Investigaciones ---
@admin.register(Investigacion)
class InvestigacionAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'autor', 'publicada')
    list_filter = ('publicada', 'autor')
    search_fields = ('titulo', 'resumen')

# --- Herramientas ---
@admin.register(Herramienta)
class HerramientaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'tipo')
    list_filter = ('tipo',)
    search_fields = ('nombre', 'descripcion')

# --- Alianzas ---
@admin.register(Alianza)
class AlianzaAdmin(admin.ModelAdmin):
    list_display = ('institucion', 'tipo', 'fecha_inicio')
    list_filter = ('tipo', 'fecha_inicio')
    search_fields = ('institucion', 'descripcion')

# --- Reportes ---
@admin.register(Reporte)
class ReporteAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'tipo', 'fecha_creacion')
    list_filter = ('tipo', 'fecha_creacion')
    search_fields = ('contenido',)
