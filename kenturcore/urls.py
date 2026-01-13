from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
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
    path('admin-panel/courses/create/', admin_views.create_course, name='admin_create_course'),
    path('admin-panel/courses/<int:id>/detail/', admin_views.course_detail, name='admin_course_detail'),
    path('admin-panel/courses/<int:id>/edit/', admin_views.edit_course, name='admin_edit_course'),
    path('admin-panel/courses/<int:id>/finalize/', admin_views.finalize_course, name='admin_finalize_course'),
    path('admin-panel/courses/<int:id>/delete/', admin_views.delete_course, name='admin_delete_course'),
    path('admin-panel/credits/', admin_views.list_credits, name='admin_credits_list'),
    #creditos
    path('admin-panel/credits/', admin_views.list_credits, name='admin_credits_list'),
    #investigations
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
    
    # ===== DOCENTE - ACTIVIDADES =====
    path('docente/cursos/<int:curso_id>/nueva-actividad/', docente_views.nueva_actividad, name='nueva_actividad'),
    path('docente/cursos/<int:curso_id>/nuevo-examen/', docente_views.nuevo_examen, name='nuevo_examen'),
    path('docente/examenes/<int:examen_id>/editar/', docente_views.editar_examen, name='editar_examen'),
    path('docente/examenes/<int:examen_id>/publicar/', docente_views.publicar_examen, name='publicar_examen'),
    path('docente/examenes/<int:examen_id>/pausar/', docente_views.pausar_examen, name='pausar_examen'),
    path('docente/examenes/<int:examen_id>/bloquear/', docente_views.bloquear_examen, name='bloquear_examen'),
    path('docente/examenes/<int:examen_id>/pregunta/<int:pregunta_id>/agregar/', docente_views.agregar_pregunta_a_examen, name='agregar_pregunta_a_examen'),
    path('docente/examenes/<int:examen_id>/banco/<int:banco_id>/agregar-todas/', docente_views.agregar_todas_preguntas_banco, name='agregar_todas_preguntas_banco'),
    path('docente/examenes/<int:examen_id>/pregunta/<int:epb_id>/eliminar/', docente_views.eliminar_pregunta_de_examen, name='eliminar_pregunta_de_examen'),
    path('docente/examenes/<int:examen_id>/pregunta/<int:epb_id>/ver/', docente_views.ver_pregunta_examen, name='ver_pregunta_examen'),
    path('docente/banco-preguntas/', docente_views.banco_preguntas_docente, name='banco_preguntas_docente'),
    path('docente/banco-preguntas/<int:banco_id>/', docente_views.ver_banco_preguntas, name='ver_banco_preguntas'),
    path('docente/banco-preguntas/<int:banco_id>/crear/', docente_views.crear_pregunta_banco, name='crear_pregunta_banco'),
    path('docente/cursos/<int:curso_id>/actividades/', docente_views.actividades_curso, name='actividades_curso'),
    path('docente/cursos/<int:curso_id>/actividades/crear/', docente_views.crear_actividad, name='crear_actividad'),
    path('docente/actividades/<int:actividad_id>/editar/', docente_views.editar_actividad, name='editar_actividad'),
    path('docente/actividades/<int:actividad_id>/eliminar/', docente_views.eliminar_actividad, name='eliminar_actividad'),
    path('docente/actividades/<int:actividad_id>/toggle/', docente_views.toggle_actividad, name='toggle_actividad'),
    path('docente/actividades/<int:actividad_id>/entregas/', docente_views.entregas_actividad, name='entregas_actividad'),
    path('docente/entregas/<int:entrega_id>/calificar/', docente_views.calificar_entrega, name='calificar_entrega'),
    path('docente/entregas/<int:entrega_id>/descargar/', docente_views.descargar_entrega, name='descargar_entrega'),
    
    # ===== DOCENTE - RECURSOS DEL CURSO =====
    path('docente/cursos/<int:curso_id>/recursos/crear/', docente_views.crear_recurso_curso, name='crear_recurso_curso'),
    path('docente/cursos/<int:curso_id>/recursos/<int:material_id>/editar/', docente_views.editar_recurso_curso, name='editar_recurso_curso'),
    path('docente/cursos/<int:curso_id>/recursos/<int:material_id>/eliminar/', docente_views.eliminar_recurso_curso, name='eliminar_recurso_curso'),
    
    # ===== DOCENTE - CALIFICACIONES Y RECURSOS =====
    path('docente/calificaciones/', docente_views.calificaciones_docente, name='calificaciones_docente'),
    path('docente/recursos/', docente_views.recursos_docente, name='recursos_docente'),
    path('docente/recursos/subir/', docente_views.subir_recurso, name='subir_recurso'),
    path('docente/recursos/<int:material_id>/eliminar/', docente_views.eliminar_recurso, name='eliminar_recurso'),
    
    # ===== DOCENTE - OTROS =====
    path('docente/estudiantes/', docente_views.estudiantes_docente, name='estudiantes_docente'),
    path('docente/reportes/', docente_views.reportes_docente, name='reportes_docente'),
    path('docente/actividades/', docente_views.actividades_docente, name='actividades_docente'),
    
    # ===== DOCENTE - AJAX =====
    path('api/verificar-codigo-curso/', docente_views.verificar_codigo_curso, name='verificar_codigo_curso'),
    
    # ===== DOCENTE - CÓDIGOS DE INSCRIPCIÓN =====
    path('docente/generar-codigos/', docente_views.generar_codigos_inscripcion, name='generar_codigos_inscripcion'),
    path('docente/curso/<int:curso_id>/codigos/', docente_views.ver_codigos_curso, name='ver_codigos_curso'),
    path('docente/curso/<int:curso_id>/estudiantes/', docente_views.estudiantes_curso, name='estudiantes_curso'),
    
    # ===== CREDITOS EDUCATIVOS =====
    path('creditos/simulador/', creditos.simulador_credito, name='simulador_credito'),
    path('creditos/estado/', creditos.estado_cuenta, name='estado_cuenta'),
    path('creditos/solicitar/', creditos.solicitar_credito, name='solicitar_credito'),
    path('creditos/mis-creditos/', creditos.lista_creditos, name='lista_creditos'),
    
    # ===== ESTUDIANTE - CURSOS =====
    path('estudiante/cursos/', estudiantes.lista_cursos, name='lista_cursos'),
    path('estudiante/cursos/<int:curso_id>/', estudiantes.detalle_curso, name='detalle_curso_estudiante'),
    path('estudiante/cursos/<int:curso_id>/abierto/', estudiantes.curso_abierto, name='curso_abierto'),
    path('estudiante/cursos/<int:curso_id>/inscribirse/', estudiantes.inscribirse_curso, name='inscribirse_curso'),
    path('estudiante/actividades/<int:actividad_id>/entregar/', estudiantes.entregar_actividad, name='entregar_actividad'),
    path('estudiante/examenes/<int:examen_id>/presentar/', estudiantes.presentar_examen, name='presentar_examen'),
    path('estudiante/examenes/<int:examen_id>/registrar/', estudiantes.registrar_respuesta_examen, name='registrar_respuesta_examen'),
    
    # ===== ESTUDIANTE - RECURSOS =====
    path('estudiante/herramientas/', estudiantes.lista_herramientas, name='lista_herramientas'),
    path('estudiante/investigaciones/', estudiantes.lista_investigaciones, name='lista_investigaciones'),
    path('estudiante/alianzas/', estudiantes.lista_alianzas, name='lista_alianzas'),
    
    # ===== ESTUDIANTE - REPORTES Y PERFIL =====
    path('estudiante/reportes/', estudiantes.lista_reportes, name='lista_reportes'),
    path('estudiante/perfil/', estudiantes.mi_perfil, name='mi_perfil'),
    path('estudiante/configuracion/', estudiantes.configuracion, name='configuracion'),
    
    
        path('docente/asignaciones/', docente_views.list_asignaciones, name='docente_asignaciones'),
    path('docente/asignaciones/<int:asignacion_id>/', docente_views.detalle_asignacion, name='docente_detalle_asignacion'),
    path('docente/codigos/<int:codigo_id>/copiar/', docente_views.copiar_codigo, name='docente_copiar_codigo'),
    
    # ===== DOCENTE - CURSOS =====
    path('docente/mis-cursos/', docente_views.mis_cursos, name='mis_cursos'),
    path('docente/cursos/crear/', docente_views.crear_curso, name='crear_curso'),
    path('docente/cursos/<int:curso_id>/editar/', docente_views.editar_curso, name='editar_curso'),
    path('docente/cursos/<int:curso_id>/', docente_views.detalle_curso_docente, name='detalle_curso_docente'),
    path('docente/cursos/<int:curso_id>/toggle/', docente_views.toggle_curso, name='toggle_curso'),
    path('docente/cursos/<int:curso_id>/eliminar/', docente_views.eliminar_curso, name='eliminar_curso'),
    
    # ===== DOCENTE - ACTIVIDADES =====
    path('docente/actividades/', docente_views.actividades_docente, name='docente_actividades'),
    path('docente/actividades/todas/', docente_views.actividades_docente, name='docente_todas_actividades'),
    path('docente/cursos/<int:curso_id>/actividades/', docente_views.actividades_curso, name='actividades_curso'),
    path('docente/actividades/crear/<int:curso_id>/', docente_views.crear_actividad, name='crear_actividad'),
    path('docente/actividades/<int:actividad_id>/editar/', docente_views.editar_actividad, name='editar_actividad'),
    path('docente/actividades/<int:actividad_id>/eliminar/', docente_views.eliminar_actividad, name='eliminar_actividad'),
    path('docente/actividades/<int:actividad_id>/toggle/', docente_views.toggle_actividad, name='toggle_actividad'),
    path('docente/actividades/<int:actividad_id>/entregas/', docente_views.entregas_actividad, name='entregas_actividad'),
    
    # ===== DOCENTE - CALIFICACIONES =====
    path('docente/calificaciones/', docente_views.calificaciones_docente, name='docente_calificaciones'),
    path('docente/entregas/<int:entrega_id>/calificar/', docente_views.calificar_entrega, name='calificar_entrega'),
    path('docente/entregas/<int:entrega_id>/descargar/', docente_views.descargar_entrega, name='descargar_entrega'),
    
    # ===== DOCENTE - ESTUDIANTES =====
    path('docente/estudiantes/', docente_views.estudiantes_docente, name='docente_estudiantes'),
    
    # ===== DOCENTE - RECURSOS =====
    path('docente/recursos/', docente_views.recursos_docente, name='recursos_docente'),
    path('docente/recursos/subir/', docente_views.subir_recurso, name='subir_recurso'),
    path('docente/recursos/<int:material_id>/eliminar/', docente_views.eliminar_recurso, name='eliminar_recurso'),
    
    # ===== DOCENTE - REPORTES =====
    path('docente/reportes/', docente_views.reportes_docente, name='reportes_docente'),
    
    path('docente/cursos/<int:curso_id>/actividades/crear/', docente_views.crear_actividad, name='crear_actividad'),
    path('docente/cursos/<int:curso_id>/examenes/crear/', docente_views.crear_examen, name='crear_examen'),
    path('docente/cursos/<int:curso_id>/recursos/subir/', docente_views.subir_recurso, name='subir_recurso'),
    path('docente/examenes/<int:examen_id>/', docente_views.detalle_examen, name='detalle_examen'),
]

# Servir archivos media en desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
