from django.contrib import admin
from django.urls import path
from kenturapp.views import (
    auth, dashboards, admin_views, creditos, 
    estudiantes, recovery_views, docente_views
)

urlpatterns = [
    # ===== DJANGO ADMIN =====
    path('admin/', admin.site.urls),
    
    # ===== AUTENTICACION =====
    path('', auth.home_view, name='home_view'),
    path('login/', auth.login_view, name='login_view'),
    path('logout/', auth.logout_view, name='logout_view'),
    path('registro/', auth.registro_view, name='registro'),
    
    # ===== RECUPERACION DE CONTRASEÑA =====
    path('password-reset/', recovery_views.PasswordResetRequestView.as_view(), name='password_reset_request'),
    path('password-reset/confirm/<uuid:token>/', recovery_views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('password-reset/status/<uuid:token>/', recovery_views.PasswordResetStatusView.as_view(), name='password_reset_status'),
    
    # ===== DASHBOARDS POR ROL =====
    path('dashboard/admin/', dashboards.dashboard_admin, name='dashboard_admin'),
    path('dashboard/docente/', dashboards.dashboard_docente, name='dashboard_docente'),
    path('dashboard/estudiante/', dashboards.dashboard_estudiante, name='dashboard_estudiante'),
    path('dashboard/aliado/', dashboards.dashboard_aliado, name='dashboard_aliado'),
    path('dashboard/cliente/', dashboards.dashboard_cliente_credito, name='dashboard_cliente_credito'),
    
    # ===== ADMIN PANEL - GESTION =====
    path('admin-panel/register-user/', admin_views.register_user, name='admin_register_user'),
    path('admin-panel/users/', admin_views.list_users, name='list_users'),
    path('admin-panel/users/edit/<int:user_id>/', admin_views.edit_user, name='edit_user'),
    path('admin-panel/users/delete/<int:user_id>/', admin_views.delete_user, name='delete_user'),
    path('admin-panel/users/toggle/<int:user_id>/', admin_views.toggle_user_status, name='toggle_user_status'),
    path('admin-panel/stats/', admin_views.admin_stats, name='admin_stats'),
    
    # ===== ADMIN PANEL - LISTAS =====
    path('admin-panel/courses/', admin_views.list_courses, name='admin_courses_list'),
    path('admin-panel/credits/', admin_views.list_credits, name='admin_credits_list'),
    path('admin-panel/investigations/', admin_views.list_investigations, name='admin_investigations_list'),
    path('admin-panel/tools/', admin_views.list_tools, name='admin_tools_list'),
    path('admin-panel/alliances/', admin_views.list_alliances, name='admin_alliances_list'),
    
    # ===== DOCENTE - CURSOS =====
    path('docente/cursos/', docente_views.mis_cursos, name='mis_cursos'),
    path('docente/cursos/crear/', docente_views.crear_curso, name='crear_curso'),
    path('docente/cursos/<int:curso_id>/editar/', docente_views.editar_curso, name='editar_curso'),
    path('docente/cursos/<int:curso_id>/detalle/', docente_views.detalle_curso_docente, name='detalle_curso_docente'),
    path('docente/cursos/<int:curso_id>/toggle/', docente_views.toggle_curso, name='toggle_curso'),
    path('docente/cursos/<int:curso_id>/eliminar/', docente_views.eliminar_curso, name='eliminar_curso'),
    
    # ===== DOCENTE - AJAX =====
    path('api/verificar-codigo-curso/', docente_views.verificar_codigo_curso, name='verificar_codigo_curso'),
    
    # ===== CREDITOS EDUCATIVOS =====
    path('creditos/simulador/', creditos.simulador_credito, name='simulador_credito'),
    path('creditos/estado/', creditos.estado_cuenta, name='estado_cuenta'),
    path('creditos/solicitar/', creditos.solicitar_credito, name='solicitar_credito'),
    path('creditos/mis-creditos/', creditos.lista_creditos, name='lista_creditos'),
    
    # ===== ESTUDIANTE - CURSOS =====
    path('estudiante/cursos/', estudiantes.lista_cursos, name='lista_cursos'),
    path('estudiante/cursos/<int:curso_id>/', estudiantes.detalle_curso, name='detalle_curso_estudiante'),
    
    # ===== ESTUDIANTE - RECURSOS =====
    path('estudiante/herramientas/', estudiantes.lista_herramientas, name='lista_herramientas'),
    path('estudiante/investigaciones/', estudiantes.lista_investigaciones, name='lista_investigaciones'),
    path('estudiante/alianzas/', estudiantes.lista_alianzas, name='lista_alianzas'),
    
    # ===== ESTUDIANTE - REPORTES Y PERFIL =====
    path('estudiante/reportes/', estudiantes.lista_reportes, name='lista_reportes'),
    path('estudiante/perfil/', estudiantes.mi_perfil, name='mi_perfil'),
    path('estudiante/configuracion/', estudiantes.configuracion, name='configuracion'),
]