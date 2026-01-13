from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    CustomUser, Curso, Actividad, MaterialDidactico, Inscripcion, 
    EntregaActividad, CreditoEducativo, Cuota, ComprobantePago,
    Investigacion, Herramienta, Alianza, Notificacion, Mensaje,
    CodigoInscripcion, NotificacionEmail, ConfiguracionSistema
)

# ===== CUSTOM USER ADMIN =====
@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ('email', 'nombres', 'apellidos', 'rol', 'is_active', 'date_joined')
    list_filter = ('rol', 'is_active', 'is_staff', 'date_joined')
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Información Personal', {'fields': ('nombres', 'apellidos', 'rol')}),
        ('Permisos', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Fechas Importantes', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'nombres', 'apellidos', 'rol', 'password1', 'password2'),
        }),
    )
    search_fields = ('email', 'nombres', 'apellidos')
    ordering = ('email',)

# ===== CURSO ADMIN =====
class ActividadInline(admin.TabularInline):
    model = Actividad
    extra = 0
    fields = ('titulo', 'tipo', 'fecha_entrega', 'ponderacion', 'activa')
    readonly_fields = ('fecha_creacion',)

class MaterialDidacticoInline(admin.TabularInline):
    model = MaterialDidactico
    extra = 0
    fields = ('titulo', 'tipo', 'archivo', 'activo', 'orden')

class InscripcionInline(admin.TabularInline):
    model = Inscripcion
    extra = 0
    fields = ('estudiante', 'estado', 'fecha_inscripcion', 'calificacion_final')
    readonly_fields = ('fecha_inscripcion',)

@admin.register(Curso)
class CursoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'docente', 'nivel', 'tipo_programa', 'activo', 'finalizado', 'fecha_creacion')
    list_filter = ('nivel', 'tipo_programa', 'activo', 'finalizado', 'fecha_creacion')
    search_fields = ('nombre', 'codigo', 'docente__nombres', 'docente__apellidos')
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion')
    
    # 🔧 CORREGIR: Remover 'estudiantes' de filter_horizontal
    # filter_horizontal = ('estudiantes',)  # ❌ QUITAR ESTA LÍNEA
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('nombre', 'descripcion', 'codigo')
        }),
        ('Configuración Académica', {
            'fields': ('docente', 'nivel', 'tipo_programa', 'creditos', 'horas_semanales')
        }),
        ('Fechas', {
            'fields': ('fecha_inicio', 'fecha_fin')
        }),
        ('Estado', {
            'fields': ('activo', 'finalizado', 'fecha_finalizacion', 'finalizado_por')
        }),
        ('Metadatos', {
            'fields': ('fecha_creacion', 'fecha_actualizacion'),
            'classes': ('collapse',)
        })
    )
    
    inlines = [InscripcionInline, ActividadInline, MaterialDidacticoInline]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('docente', 'finalizado_por')

# ===== ACTIVIDAD ADMIN =====
@admin.register(Actividad)
class ActividadAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'curso', 'tipo', 'fecha_entrega', 'ponderacion', 'activa', 'bloqueada')
    list_filter = ('tipo', 'activa', 'bloqueada', 'fecha_entrega')
    search_fields = ('titulo', 'curso__nombre')
    readonly_fields = ('fecha_creacion',)
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('curso', 'titulo', 'descripcion', 'tipo')
        }),
        ('Configuración', {
            'fields': ('fecha_entrega', 'hora_entrega', 'archivo')
        }),
        ('Calificación', {
            'fields': ('ponderacion', 'puntaje_maximo')
        }),
        ('Opciones Avanzadas', {
            'fields': ('activa', 'bloqueada', 'permite_entrega_tardia', 'penalizacion_tardia')
        })
    )

# ===== INSCRIPCION ADMIN =====
@admin.register(Inscripcion)
class InscripcionAdmin(admin.ModelAdmin):
    list_display = ('estudiante', 'curso', 'estado', 'fecha_inscripcion', 'calificacion_final', 'progreso')
    list_filter = ('estado', 'fecha_inscripcion')
    search_fields = ('estudiante__nombres', 'estudiante__apellidos', 'curso__nombre')
    readonly_fields = ('fecha_inscripcion',)
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('estudiante', 'curso', 'codigo_inscripcion')
        }),
        ('Estado', {
            'fields': ('estado', 'aprobada_por', 'fecha_aprobacion', 'motivo_rechazo')
        }),
        ('Calificación y Progreso', {
            'fields': ('calificacion_final', 'progreso')
        }),
        ('Notificaciones', {
            'fields': ('notificacion_aprobacion_enviada', 'notificacion_rechazo_enviada')
        })
    )

# ===== ENTREGA ACTIVIDAD ADMIN =====
@admin.register(EntregaActividad)
class EntregaActividadAdmin(admin.ModelAdmin):
    list_display = ('estudiante', 'actividad', 'fecha_entrega', 'calificacion', 'estado', 'calificado_por')
    list_filter = ('estado', 'fecha_entrega', 'fecha_limite_superada')
    search_fields = ('estudiante__nombres', 'actividad__titulo')
    readonly_fields = ('fecha_entrega', 'fecha_calificacion')

# ===== CODIGO INSCRIPCION ADMIN =====
@admin.register(CodigoInscripcion)
class CodigoInscripcionAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'estudiante', 'curso', 'estado', 'fecha_generacion', 'fecha_vencimiento')
    list_filter = ('estado', 'fecha_generacion')
    search_fields = ('codigo', 'estudiante__nombres', 'curso__nombre')
    readonly_fields = ('codigo', 'fecha_generacion', 'fecha_uso')

# ===== CREDITO EDUCATIVO ADMIN =====
class CuotaInline(admin.TabularInline):
    model = Cuota
    extra = 0
    readonly_fields = ('dias_mora', 'valor_mora')

@admin.register(CreditoEducativo)
class CreditoEducativoAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'monto_solicitado', 'monto_aprobado', 'estado', 'fecha_solicitud')
    list_filter = ('estado', 'fecha_solicitud')
    search_fields = ('usuario__nombres', 'usuario__email')
    readonly_fields = ('fecha_solicitud',)
    
    fieldsets = (
        ('Información del Solicitante', {
            'fields': ('usuario', 'telefono_contacto', 'direccion')
        }),
        ('Detalles del Crédito', {
            'fields': ('monto_solicitado', 'monto_aprobado', 'capacidad_pago')
        }),
        ('Términos', {
            'fields': ('tasa_interes', 'tasa_mora', 'plazo_meses')
        }),
        ('Negociación', {
            'fields': ('plazo_negociado', 'tasa_negociada', 'negociacion_aprobada', 'comentarios_negociacion')
        }),
        ('Estado y Fechas', {
            'fields': ('estado', 'fecha_aprobacion', 'fecha_desembolso')
        }),
        ('Documentos', {
            'fields': ('documento_identidad', 'certificado_estudios', 'comprobante_ingresos')
        }),
        ('Evaluación', {
            'fields': ('evaluado_por', 'comentarios_evaluacion')
        })
    )
    
    inlines = [CuotaInline]

# ===== CUOTA ADMIN =====
@admin.register(Cuota)
class CuotaAdmin(admin.ModelAdmin):
    list_display = ('credito', 'numero', 'valor', 'fecha_vencimiento', 'estado', 'dias_mora')
    list_filter = ('estado', 'fecha_vencimiento')
    search_fields = ('credito__usuario__nombres',)
    readonly_fields = ('dias_mora', 'valor_mora')

# ===== INVESTIGACION ADMIN =====
@admin.register(Investigacion)
class InvestigacionAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'autor', 'area', 'estado', 'fecha_publicacion', 'descargas')
    list_filter = ('estado', 'area', 'fecha_publicacion')
    search_fields = ('titulo', 'autor__nombres')
    filter_horizontal = ('coautores',)
    readonly_fields = ('descargas', 'fecha_creacion', 'fecha_actualizacion')

# ===== HERRAMIENTA ADMIN =====
@admin.register(Herramienta)
class HerramientaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'tipo', 'activa', 'orden')
    list_filter = ('tipo', 'activa')
    search_fields = ('nombre', 'descripcion')
    filter_horizontal = ('recomendada_para',)

# ===== ALIANZA ADMIN =====
@admin.register(Alianza)
class AlianzaAdmin(admin.ModelAdmin):
    list_display = ('institucion', 'tipo', 'estado', 'fecha_inicio', 'fecha_fin')
    list_filter = ('tipo', 'estado', 'fecha_inicio')
    search_fields = ('institucion', 'contacto_nombre')
    filter_horizontal = ('beneficiarios',)

# ===== NOTIFICACION ADMIN =====
@admin.register(Notificacion)
class NotificacionAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'tipo', 'titulo', 'leida', 'fecha_creacion')
    list_filter = ('tipo', 'leida', 'fecha_creacion')
    search_fields = ('usuario__nombres', 'titulo')
    readonly_fields = ('fecha_creacion', 'fecha_lectura')

# ===== NOTIFICACION EMAIL ADMIN =====
@admin.register(NotificacionEmail)
class NotificacionEmailAdmin(admin.ModelAdmin):
    list_display = ('destinatario', 'tipo', 'asunto', 'estado', 'fecha_creacion', 'intentos_envio')
    list_filter = ('tipo', 'estado', 'fecha_creacion')
    search_fields = ('destinatario__email', 'asunto')
    readonly_fields = ('fecha_creacion', 'fecha_envio')

# ===== MENSAJE ADMIN =====
@admin.register(Mensaje)
class MensajeAdmin(admin.ModelAdmin):
    list_display = ('remitente', 'destinatario', 'asunto', 'leido', 'fecha_envio')
    list_filter = ('leido', 'fecha_envio')
    search_fields = ('remitente__nombres', 'destinatario__nombres', 'asunto')
    readonly_fields = ('fecha_envio', 'fecha_lectura')

# ===== MATERIAL DIDACTICO ADMIN =====
@admin.register(MaterialDidactico)
class MaterialDidacticoAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'curso', 'tipo', 'activo', 'orden', 'fecha_subida')
    list_filter = ('tipo', 'activo', 'fecha_subida')
    search_fields = ('titulo', 'curso__nombre')
    readonly_fields = ('fecha_subida',)

# ===== CONFIGURACION SISTEMA ADMIN =====
@admin.register(ConfiguracionSistema)
class ConfiguracionSistemaAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'tasa_interes_default', 'permite_negociacion_creditos', 'fecha_actualizacion')
    readonly_fields = ('fecha_actualizacion',)
    
    fieldsets = (
        ('Configuraciones de Crédito', {
            'fields': ('tasa_interes_default', 'tasa_mora_default', 'permite_negociacion_creditos', 'tasa_minima_negociacion', 'tasa_maxima_negociacion')
        }),
        ('Alertas y Notificaciones', {
            'fields': ('dias_alerta_cuota', 'dias_alerta_actividad', 'email_remitente')
        }),
        ('Otros', {
            'fields': ('dias_validez_codigo',)
        }),
        ('Metadatos', {
            'fields': ('fecha_actualizacion', 'actualizado_por'),
            'classes': ('collapse',)
        })
    )

# ===== COMPROBANTE PAGO ADMIN =====
@admin.register(ComprobantePago)
class ComprobantePagoAdmin(admin.ModelAdmin):
    list_display = ('cuota', 'fecha_envio', 'aprobado')
    list_filter = ('aprobado', 'fecha_envio')
    readonly_fields = ('fecha_envio',)
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('cuota__credito__usuario')

# ===== CONFIGURACION SITE =====
admin.site.site_header = 'Kentur - Panel de Administración'
admin.site.site_title = 'Kentur Admin'
admin.site.index_title = 'Bienvenido al Panel de Administración de Kentur'