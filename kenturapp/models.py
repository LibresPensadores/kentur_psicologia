from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid
import random
import string
from datetime import timedelta, datetime, time

# ------------------------------
# User Manager
# ------------------------------
class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("El usuario debe tener un correo electronico")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        if not extra_fields.get('is_staff') or not extra_fields.get('is_superuser'):
            raise ValueError("El superusuario debe tener is_staff y is_superuser en True.")
        return self.create_user(email, password, **extra_fields)

# ------------------------------
# Custom User
# ------------------------------
class CustomUser(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = [
        ("admin", "Administrador"),
        ("docente", "Docente"),
        ("estudiante", "Estudiante"),
        ("aliado", "Aliado"),
        ("cliente", "Cliente Credito"),
    ]

    email = models.EmailField(unique=True)
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    rol = models.CharField(max_length=20, choices=ROLE_CHOICES)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['nombres', 'apellidos', 'rol']

    def __str__(self):
        return f"{self.nombres} {self.apellidos} ({self.email})"
    
    def get_full_name(self):
        """Retorna el nombre completo del usuario"""
        return f"{self.nombres} {self.apellidos}".strip()

# ------------------------------
# Plataforma Academica
# ------------------------------
class ProgramaFormacion(models.Model):
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField()
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    docentes_inscritos = models.ManyToManyField(CustomUser, limit_choices_to={'rol': 'docente'})

class Curso(models.Model):
    """Modelo actualizado con tipo_programa, finalización y fechas"""
    NIVEL_CHOICES = [
        ('basico', 'Basico'),
        ('intermedio', 'Intermedio'),
        ('avanzado', 'Avanzado'),
    ]
    
    TIPO_PROGRAMA_CHOICES = [
        ('curso', 'Curso'),
        ('taller', 'Taller'),
        ('seminario', 'Seminario'),
        ('diplomado', 'Diplomado'),
        ('certificacion', 'Certificación'),
    ]
    
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True, null=True)
    codigo = models.CharField(max_length=20, unique=True)
    creditos = models.PositiveIntegerField(default=3)
    horas_semanales = models.PositiveIntegerField(default=4)
    nivel = models.CharField(max_length=20, choices=NIVEL_CHOICES, default='basico')
    tipo_programa = models.CharField(max_length=20, choices=TIPO_PROGRAMA_CHOICES, default='curso', help_text="Tipo de programa formativo")
    docente = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'rol': 'docente'}, related_name='cursos_docente')
    
    estudiantes = models.ManyToManyField(
        CustomUser, 
        through='Inscripcion', 
        related_name='cursos_estudiante', 
        limit_choices_to={'rol': 'estudiante'}, 
        blank=True,
        through_fields=('curso', 'estudiante')
    )
    
    activo = models.BooleanField(default=True)
    finalizado = models.BooleanField(default=False)
    fecha_finalizacion = models.DateTimeField(null=True, blank=True)
    finalizado_por = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='cursos_finalizados', limit_choices_to={'rol__in': ['admin', 'docente']})
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    fecha_inicio = models.DateField(null=True, blank=True)
    fecha_fin = models.DateField(null=True, blank=True)
    documentos_eliminados = models.BooleanField(default=False, help_text="Si los documentos fueron eliminados al finalizar")
    estudiantes_removidos = models.BooleanField(default=False, help_text="Si los estudiantes fueron removidos al finalizar")
    backup_datos_realizado = models.BooleanField(default=False, help_text="Si se realizó backup antes de eliminar")
    ruta_backup = models.CharField(max_length=500, blank=True, null=True, help_text="Ruta del backup realizado")

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Curso'
        verbose_name_plural = 'Cursos'

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"
    
    def get_nivel_display(self):
        return dict(self.NIVEL_CHOICES).get(self.nivel, self.nivel)
    
    def finalizar_curso(self, usuario):
        """Finaliza el curso y limpia datos asociados"""
        self.finalizado = True
        self.fecha_finalizacion = timezone.now()
        self.finalizado_por = usuario
        self.activo = False
        self.save()
        return True
    
    def finalizar_curso_completo(self, usuario, eliminar_documentos=True, remover_estudiantes=True, crear_backup=True):
        """Finaliza el curso completamente con limpieza de datos"""
        from django.core import serializers

        if crear_backup and not self.backup_datos_realizado:
            backup_data = {
                'curso': serializers.serialize('json', [self]),
                'inscripciones': serializers.serialize('json', self.inscripciones.all()),
                'actividades': serializers.serialize('json', self.actividades.all()),
                'materiales': serializers.serialize('json', self.materiales.all()),
            }
            self.ruta_backup = f"backup_curso_{self.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.json"
            self.backup_datos_realizado = True

        self.finalizado = True
        self.fecha_finalizacion = timezone.now()
        self.finalizado_por = usuario
        self.activo = False
        
        if eliminar_documentos:
            for actividad in self.actividades.all():
                actividad.entregas.all().delete()
            self.materiales.all().delete()
            self.documentos_eliminados = True
        
        if remover_estudiantes:
            inscripciones_activas = self.inscripciones.filter(estado='activa')
            for inscripcion in inscripciones_activas:
                inscripcion.estado = 'completada'
                inscripcion.save()
                Notificacion.objects.create(
                    usuario=inscripcion.estudiante,
                    tipo='sistema',
                    titulo='Curso Finalizado',
                    mensaje=f'El curso "{self.nombre}" ha sido finalizado oficialmente.',
                )
            self.estudiantes_removidos = True
        
        self.save()
        return True

class Actividad(models.Model):
    """Modelo actualizado con tipos, ponderación y bloqueo"""
    TIPO_CHOICES = [
        ('tarea', 'Tarea'),
        ('examen', 'Examen'),
        ('quiz', 'Quiz'),
        ('proyecto', 'Proyecto'),
        ('profundizacion', 'Profundización'),
        ('seminario', 'Seminario'),
        ('diplomado', 'Diplomado'),
        ('participacion', 'Participación'),
        ('otro', 'Otro'),
    ]
    
    curso = models.ForeignKey(Curso, on_delete=models.CASCADE, related_name='actividades')
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField()
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='tarea', help_text="Tipo de actividad")
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_entrega = models.DateField()
    hora_entrega = models.TimeField(default='23:59:00', help_text="Hora límite de entrega")
    archivo = models.FileField(upload_to='actividades/', blank=True, null=True)
    activa = models.BooleanField(default=True)
    ponderacion = models.FloatField(default=0.0, validators=[MinValueValidator(0.0), MaxValueValidator(100.0)], help_text="Porcentaje que vale esta actividad del total del curso (0-100)")
    puntaje_maximo = models.FloatField(default=5.0, validators=[MinValueValidator(0.0), MaxValueValidator(5.0)], help_text="Nota máxima de la actividad (0.0 - 5.0)")
    permite_entrega_tardia = models.BooleanField(default=False)
    penalizacion_tardia = models.FloatField(default=0.0, help_text="Puntos a descontar por entrega tardía")
    bloqueada = models.BooleanField(default=False, help_text="Si está bloqueada, no se pueden hacer entregas")
    fecha_limite_estricta = models.BooleanField(default=True, help_text="Si se bloquea automáticamente después de la fecha límite")
    razon_bloqueo = models.CharField(max_length=200, blank=True, null=True, help_text="Razón por la cual está bloqueada")
    bloqueada_por = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='actividades_bloqueadas')
    fecha_bloqueo = models.DateTimeField(null=True, blank=True)
    calificacion_manual_habilitada = models.BooleanField(default=True, help_text="Permite calificación manual del docente")
    
    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Actividad'
        verbose_name_plural = 'Actividades'

    def __str__(self):
        return f"{self.get_tipo_display()} - {self.titulo} ({self.curso.nombre})"
    
    def esta_vencida(self):
        """Verifica si la fecha de entrega ya pasó"""
        fecha_hora_limite = datetime.combine(self.fecha_entrega, self.hora_entrega or time(23, 59))
        fecha_hora_limite = timezone.make_aware(fecha_hora_limite)
        return timezone.now() > fecha_hora_limite
    
    def bloquear_si_vencida(self):
        """Bloquea automáticamente si está vencida y no permite entregas tardías"""
        if self.esta_vencida() and not self.permite_entrega_tardia:
            self.bloqueada = True
            self.razon_bloqueo = "Actividad vencida - Bloqueo automático"
            self.fecha_bloqueo = timezone.now()
            self.save()
            return True
        return False
    
    def auto_bloquear_si_vencida(self):
        """Bloquea automáticamente si está vencida y tiene fecha límite estricta"""
        if self.fecha_limite_estricta and self.esta_vencida() and not self.permite_entrega_tardia:
            self.bloqueada = True
            self.razon_bloqueo = "Actividad vencida - Bloqueo automático"
            self.fecha_bloqueo = timezone.now()
            self.bloqueada_por = None
            self.save()
            return True
        return False
    
    def bloquear_manualmente(self, usuario, razon="Bloqueada manualmente"):
        """Permite al docente bloquear manualmente"""
        self.bloqueada = True
        self.razon_bloqueo = razon
        self.fecha_bloqueo = timezone.now()
        self.bloqueada_por = usuario
        self.save()
    
    def desbloquear(self, usuario):
        """Desbloquea la actividad"""
        self.bloqueada = False
        self.razon_bloqueo = f"Desbloqueada por {usuario.nombres} el {timezone.now().strftime('%d/%m/%Y %H:%M')}"
        self.bloqueada_por = usuario
        self.save()
    
    def puede_entregar(self):
        """Verifica si se puede hacer una entrega"""
        if self.bloqueada:
            return False
        if self.esta_vencida() and not self.permite_entrega_tardia:
            return False
        return self.activa

class MaterialDidactico(models.Model):
    TIPO_CHOICES = [
        ('documento', 'Documento'),
        ('video', 'Video'),
        ('presentacion', 'Presentación'),
        ('enlace', 'Enlace Externo'),
        ('otro', 'Otro'),
    ]
    
    curso = models.ForeignKey(Curso, on_delete=models.CASCADE, related_name='materiales')
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True, null=True)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='documento')
    archivo = models.FileField(upload_to='materiales/', blank=True, null=True)
    url_externa = models.URLField(blank=True, null=True, help_text="URL si es un enlace externo")
    fecha_subida = models.DateTimeField(auto_now_add=True)
    activo = models.BooleanField(default=True)
    orden = models.PositiveIntegerField(default=0, help_text="Orden de visualización")
    
    class Meta:
        ordering = ['orden', '-fecha_subida']
        verbose_name = 'Material Didáctico'
        verbose_name_plural = 'Materiales Didácticos'
    
    def __str__(self):
        return f"{self.titulo} - {self.curso.nombre}"

class CodigoInscripcion(models.Model):
    """Códigos únicos para inscripción a cursos"""
    ESTADO_CHOICES = [
        ('activo', 'Activo'),
        ('usado', 'Usado'),
        ('vencido', 'Vencido'),
        ('cancelado', 'Cancelado'),
    ]
    
    codigo = models.CharField(max_length=20, unique=True, editable=False)
    curso = models.ForeignKey(Curso, on_delete=models.CASCADE, related_name='codigos_inscripcion')
    estudiante = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='codigos_asignados', limit_choices_to={'rol': 'estudiante'}, null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='activo')
    fecha_generacion = models.DateTimeField(auto_now_add=True)
    fecha_vencimiento = models.DateTimeField(null=True, blank=True)
    fecha_uso = models.DateTimeField(null=True, blank=True)
    generado_por = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='codigos_generados', limit_choices_to={'rol__in': ['admin', 'docente']})
    notas = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-fecha_generacion']
        verbose_name = 'Código de Inscripción'
        verbose_name_plural = 'Códigos de Inscripción'
    
    def __str__(self):
        if self.estudiante:
            return f"{self.codigo} - {self.estudiante.nombres} ({self.curso.nombre})"
        return f"{self.codigo} - Sin asignar ({self.curso.nombre})"
    
    def save(self, *args, **kwargs):
        if not self.codigo:
            self.codigo = self.generar_codigo_unico()
        super().save(*args, **kwargs)
    
    def generar_codigo_unico(self):
        """Genera un código único de 12 caracteres"""
        while True:
            codigo = ''.join(random.choices(string.ascii_uppercase + string.digits, k=12))
            if not CodigoInscripcion.objects.filter(codigo=codigo).exists():
                return codigo
    
    def esta_vencido(self):
        """Verifica si el código está vencido"""
        if self.fecha_vencimiento:
            return timezone.now() > self.fecha_vencimiento
        return False
    
    def puede_usarse(self):
        """Verifica si el código puede ser usado"""
        return self.estado == 'activo' and not self.esta_vencido()

class Inscripcion(models.Model):
    """Modelo actualizado con código de inscripción y seguimiento"""
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente Verificación'),
        ('verificando', 'En Verificación'),
        ('aprobada', 'Aprobada'),
        ('rechazada', 'Rechazada'),
        ('activa', 'Activa'),
        ('completada', 'Completada'),
        ('retirada', 'Retirada'),
    ]
    
    estudiante = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'rol': 'estudiante'}, related_name='inscripciones')
    curso = models.ForeignKey(Curso, on_delete=models.CASCADE, related_name='inscripciones')
    codigo_inscripcion = models.ForeignKey(CodigoInscripcion, on_delete=models.SET_NULL, null=True, blank=True, related_name='inscripcion_usada')
    fecha_inscripcion = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    aprobada_por = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='inscripciones_aprobadas', limit_choices_to={'rol__in': ['admin', 'docente']})
    fecha_aprobacion = models.DateTimeField(null=True, blank=True)
    motivo_rechazo = models.TextField(blank=True, null=True)
    calificacion_final = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0.0), MaxValueValidator(5.0)])
    progreso = models.PositiveIntegerField(default=0, validators=[MaxValueValidator(100)], help_text="Porcentaje de progreso 0-100")
    notificacion_aprobacion_enviada = models.BooleanField(default=False)
    notificacion_rechazo_enviada = models.BooleanField(default=False)
    requiere_verificacion_adicional = models.BooleanField(default=False, help_text="Requiere verificación adicional del admin")
    documentos_verificados = models.BooleanField(default=False, help_text="Documentos del estudiante verificados")
    fecha_verificacion_documentos = models.DateTimeField(null=True, blank=True)
    verificado_documentos_por = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='documentos_verificados')
    
    class Meta:
        ordering = ['-fecha_inscripcion']
        verbose_name = 'Inscripción'
        verbose_name_plural = 'Inscripciones'
        unique_together = ['estudiante', 'curso']
    
    def __str__(self):
        return f"{self.estudiante.nombres} {self.estudiante.apellidos} - {self.curso.nombre}"
    
    def calcular_calificacion_final(self):
        """Calcula la calificación final basada en las ponderaciones de las actividades"""
        from django.db.models import Sum
        
        entregas = EntregaActividad.objects.filter(
            estudiante=self.estudiante,
            actividad__curso=self.curso,
            estado='calificada'
        ).select_related('actividad')
        
        if not entregas.exists():
            return None
        
        nota_final = 0.0
        ponderacion_total = 0.0
        
        for entrega in entregas:
            if entrega.calificacion is not None:
                porcentaje_obtenido = (entrega.calificacion / entrega.actividad.puntaje_maximo)
                nota_ponderada = porcentaje_obtenido * (entrega.actividad.ponderacion or 0)
                nota_final += nota_ponderada
                ponderacion_total += entrega.actividad.ponderacion or 0
        
        if ponderacion_total > 0:
            nota_final = (nota_final / ponderacion_total) * 5.0
            return round(nota_final, 2)
        
        return None
    
    def actualizar_calificacion_final(self):
        """Actualiza y guarda la calificación final"""
        self.calificacion_final = self.calcular_calificacion_final()
        self.save()
    
    def aprobar_inscripcion(self, admin_user, observaciones=""):
        """Aprueba la inscripción después de verificación"""
        self.estado = 'aprobada'
        self.aprobada_por = admin_user
        self.fecha_aprobacion = timezone.now()
        if observaciones:
            self.motivo_rechazo = observaciones
        if self.codigo_inscripcion:
            self.codigo_inscripcion.estado = 'usado'
            self.codigo_inscripcion.fecha_uso = timezone.now()
            self.codigo_inscripcion.save()
        self.save()
        Notificacion.objects.create(
            usuario=self.estudiante,
            tipo='inscripcion',
            titulo='Inscripción Aprobada',
            mensaje=f'Tu inscripción al curso "{self.curso.nombre}" ha sido aprobada.',
            url=f'/estudiante/cursos/{self.curso.id}/'
        )

class EntregaActividad(models.Model):
    """Modelo actualizado con seguimiento de calificaciones"""
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('entregada', 'Entregada'),
        ('calificada', 'Calificada'),
        ('retrasada', 'Retrasada'),
        ('rechazada', 'Rechazada'),
    ]
    
    actividad = models.ForeignKey(Actividad, on_delete=models.CASCADE, related_name='entregas')
    estudiante = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'rol': 'estudiante'})
    archivo_entregado = models.FileField(upload_to='entregas/', blank=True, null=True)
    fecha_entrega = models.DateTimeField(auto_now_add=True)
    calificacion = models.FloatField(blank=True, null=True, validators=[MinValueValidator(0.0), MaxValueValidator(5.0)], help_text="Calificación de 0.0 a 5.0")
    comentarios = models.TextField(blank=True, null=True, help_text="Comentarios del docente")
    calificado_por = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='calificaciones_realizadas', limit_choices_to={'rol': 'docente'})
    fecha_calificacion = models.DateTimeField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='entregada')
    fecha_limite_superada = models.BooleanField(default=False, help_text="Indica si la entrega fue tardía")
    notificacion_calificacion_enviada = models.BooleanField(default=False)
    calificacion_manual = models.BooleanField(default=False, help_text="Calificación ingresada manualmente por el docente")
    porcentaje_actividad = models.FloatField(null=True, blank=True, help_text="Porcentaje que representa esta actividad en el curso")
    visible_estudiante = models.BooleanField(default=True, help_text="Si la calificación es visible para el estudiante")
    requiere_revision = models.BooleanField(default=False, help_text="Marcada para revisión posterior")
    
    class Meta:
        ordering = ['-fecha_entrega']
        verbose_name = 'Entrega de Actividad'
        verbose_name_plural = 'Entregas de Actividades'
        unique_together = ['actividad', 'estudiante']
    
    def __str__(self):
        return f"{self.estudiante.nombres} - {self.actividad.titulo}"
    
    def get_estado_display_badge(self):
        """Retorna la clase CSS del badge para el estado"""
        badges = {
            'pendiente': 'bg-warning',
            'entregada': 'bg-info',
            'calificada': 'bg-success',
            'retrasada': 'bg-danger',
            'rechazada': 'bg-secondary',
        }
        return badges.get(self.estado, 'bg-secondary')
    
    def calificar(self, nota, comentarios, docente):
        """Califica la entrega y actualiza el estado"""
        self.calificacion = nota
        self.comentarios = comentarios
        self.calificado_por = docente
        self.fecha_calificacion = timezone.now()
        self.estado = 'calificada'
        self.save()
        
        inscripcion = Inscripcion.objects.filter(
            estudiante=self.estudiante,
            curso=self.actividad.curso
        ).first()
        
        if inscripcion:
            inscripcion.actualizar_calificacion_final()
    
    def calificar_manual(self, nota, comentarios, docente, porcentaje_curso=None):
        """Calificación manual con control de porcentaje"""
        self.calificacion = nota
        self.comentarios = comentarios
        self.calificado_por = docente
        self.fecha_calificacion = timezone.now()
        self.estado = 'calificada'
        self.calificacion_manual = True
        if porcentaje_curso is not None:
            self.porcentaje_actividad = porcentaje_curso
        self.save()
        inscripcion = Inscripcion.objects.filter(
            estudiante=self.estudiante,
            curso=self.actividad.curso
        ).first()
        if inscripcion:
            inscripcion.actualizar_calificacion_final()

# ===== Sistema de Banco de Preguntas =====

class BancoDocente(models.Model):
    """Contenedor de bancos de preguntas por docente"""
    docente = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'rol': 'docente'}, related_name='bancos_preguntas')
    nombre = models.CharField(max_length=200, help_text="Nombre del banco (ej: Matemáticas I, Biología)")
    descripcion = models.TextField(blank=True, null=True, help_text="Descripción y alcance del banco")
    materia = models.CharField(max_length=100, blank=True, null=True, help_text="Materia principal")
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    activo = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Banco de Docente'
        verbose_name_plural = 'Bancos de Docentes'
        unique_together = ['docente', 'nombre']
        indexes = [
            models.Index(fields=['docente', 'activo']),
        ]
    
    def __str__(self):
        return f"{self.nombre} - {self.docente.nombres}"
    
    def total_preguntas(self):
        """Retorna el total de preguntas en este banco"""
        return self.preguntas.count()
    
    def preguntas_por_tipo(self):
        """Retorna cantidad de preguntas por tipo"""
        from django.db.models import Count
        return self.preguntas.values('tipo_pregunta').annotate(total=Count('id'))


class BancoPreguntas(models.Model):
    """Banco de preguntas reutilizables para docentes"""
    
    TIPO_PREGUNTA_CHOICES = [
        ('seleccion_simple', 'Selección Múltiple (4 opciones A, B, C, D)'),
        ('seleccion_extendida', 'Selección Múltiple (5 opciones A, B, C, D, E)'),
        ('verdadero_falso', 'Verdadero/Falso'),
        ('emparejar', 'Emparejar Columnas'),
        ('ensayo', 'Pregunta Abierta (Ensayo)'),
        ('selector_palabras', 'Selector de Palabras'),
    ]
    
    # Información básica
    titulo = models.CharField(max_length=300)
    descripcion = models.TextField(blank=True, null=True)
    
    # Categorización
    materia = models.CharField(max_length=100, help_text="Materia o tema")
    nivel_dificultad = models.CharField(max_length=20, choices=[
        ('facil', 'Fácil'),
        ('medio', 'Medio'),
        ('dificil', 'Difícil'),
        ('experto', 'Experto')
    ], default='medio')
    
    tipo_pregunta = models.CharField(max_length=30, choices=TIPO_PREGUNTA_CHOICES)
    
    # Relación con banco
    banco = models.ForeignKey(BancoDocente, on_delete=models.CASCADE, related_name='preguntas', help_text="Banco al que pertenece esta pregunta")    # Metadata
    creado_por = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='banco_preguntas')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    # Control
    activa = models.BooleanField(default=True, help_text="Pregunta disponible para usar")
    puntaje_sugerido = models.FloatField(default=1.0, validators=[MinValueValidator(0.1)])
    
    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Pregunta del Banco'
        verbose_name_plural = 'Banco de Preguntas'
        indexes = [
            models.Index(fields=['creado_por', 'tipo_pregunta']),
            models.Index(fields=['materia', 'nivel_dificultad']),
        ]
    
    def __str__(self):
        return f"{self.titulo} ({self.get_tipo_pregunta_display()})"
    
    def get_opciones(self):
        """Retorna opciones según tipo de pregunta"""
        if self.tipo_pregunta in ['seleccion_simple', 'seleccion_extendida']:
            return self.opciones_seleccion.all().order_by('orden')
        elif self.tipo_pregunta == 'emparejar':
            return self.parejas.all().order_by('orden')
        elif self.tipo_pregunta == 'selector_palabras':
            return self.selector_palabras.all().order_by('orden')
        return None


class OpcionBancoPreguntas(models.Model):
    """Opciones para preguntas de selección múltiple en el banco"""
    pregunta = models.ForeignKey(BancoPreguntas, on_delete=models.CASCADE, related_name='opciones_seleccion', 
                                limit_choices_to={'tipo_pregunta__in': ['seleccion_simple', 'seleccion_extendida']})
    
    LETRA_CHOICES = [('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D'), ('E', 'E')]
    
    letra = models.CharField(max_length=1, choices=LETRA_CHOICES)
    texto = models.TextField()
    es_correcta = models.BooleanField(default=False)
    orden = models.PositiveIntegerField()
    
    class Meta:
        ordering = ['pregunta', 'orden']
        unique_together = ['pregunta', 'orden']
        verbose_name = 'Opción de Banco'
        verbose_name_plural = 'Opciones del Banco'
    
    def __str__(self):
        return f"{self.pregunta.titulo} - Opción {self.letra}"


class ParejaEmparejarBanco(models.Model):
    """Pares para preguntas de emparejar en el banco"""
    pregunta = models.ForeignKey(BancoPreguntas, on_delete=models.CASCADE, related_name='parejas',
                                limit_choices_to={'tipo_pregunta': 'emparejar'})
    
    columna_izquierda = models.CharField(max_length=200, help_text="Concepto o acción (ej: 'La acción de vivir')")
    columna_derecha = models.CharField(max_length=200, help_text="Respuesta (ej: 'vida')")
    orden = models.PositiveIntegerField()
    
    class Meta:
        ordering = ['pregunta', 'orden']
        unique_together = ['pregunta', 'orden']
        verbose_name = 'Pareja de Emparejar'
        verbose_name_plural = 'Parejas de Emparejar'
    
    def __str__(self):
        return f"{self.pregunta.titulo} - Pareja {self.orden}"


class SelectorPalabrasBanco(models.Model):
    """Opciones para preguntas de selector de palabras en el banco"""
    pregunta = models.ForeignKey(BancoPreguntas, on_delete=models.CASCADE, related_name='selector_palabras',
                                limit_choices_to={'tipo_pregunta': 'selector_palabras'})
    
    texto_base = models.TextField(help_text="Texto con espacios en blanco (ej: 'La acción de ___ es vivir')")
    palabra_correcta = models.CharField(max_length=200, help_text="Palabra que completa correctamente")
    palabras_distractor = models.JSONField(help_text="Lista de palabras distractoras (ej: ['correr', 'saltar', 'dormir'])")
    orden = models.PositiveIntegerField()
    
    class Meta:
        ordering = ['pregunta', 'orden']
        unique_together = ['pregunta', 'orden']
        verbose_name = 'Pregunta de Selector'
        verbose_name_plural = 'Preguntas de Selector'
    
    def __str__(self):
        return f"{self.pregunta.titulo} - Selector {self.orden}"


class ExamenPreguntaBanco(models.Model):
    """Relación entre Examen y Preguntas del Banco"""
    # Nota: Examen se define después, pero Django resuelve ForeignKeys por nombre
    examen = models.ForeignKey('Examen', on_delete=models.CASCADE, related_name='preguntas_banco')
    pregunta_banco = models.ForeignKey(BancoPreguntas, on_delete=models.CASCADE, related_name='usada_en_examenes')
    
    orden = models.PositiveIntegerField()
    puntaje_asignado = models.FloatField(help_text="Puntaje final asignado para este examen")
    
    class Meta:
        ordering = ['examen', 'orden']
        unique_together = ['examen', 'orden']
        verbose_name = 'Pregunta del Examen (del Banco)'
        verbose_name_plural = 'Preguntas del Examen (del Banco)'
    
    def __str__(self):
        return f"{self.examen.titulo} - Pregunta {self.orden}"

# ------------------------------
# Sistema de Exámenes
# ------------------------------
class Examen(models.Model):
    """Modelo principal para exámenes estructurados"""
    TIPO_EXAMEN_CHOICES = [
        ('quiz', 'Quiz'),
        ('parcial', 'Examen Parcial'),
        ('final', 'Examen Final'),
        ('recuperacion', 'Examen de Recuperación'),
        ('extraordinario', 'Examen Extraordinario'),
        ('competencias', 'Evaluación de Competencias'),
    ]
    
    ESTADO_CHOICES = [
        ('borrador', 'Borrador'),
        ('activo', 'Activo'),
        ('cerrado', 'Cerrado'),
        ('calificado', 'Calificado'),
        ('publicado', 'Publicado'),
    ]
    
    curso = models.ForeignKey(Curso, on_delete=models.CASCADE, related_name='examenes')
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField(help_text="Instrucciones generales del examen")
    tipo_examen = models.CharField(max_length=20, choices=TIPO_EXAMEN_CHOICES, default='quiz')
    fecha_inicio = models.DateTimeField(help_text="Fecha y hora de inicio del examen")
    fecha_fin = models.DateTimeField(help_text="Fecha y hora de cierre del examen")
    duracion_minutos = models.PositiveIntegerField(help_text="Duración en minutos (0 = sin límite)", default=0)
    intentos_permitidos = models.PositiveIntegerField(default=1, help_text="Número de intentos permitidos")
    requiere_camara = models.BooleanField(default=False, help_text="Requiere activar cámara durante el examen")
    permite_regresar = models.BooleanField(default=True, help_text="Permite regresar a preguntas anteriores")
    mostrar_resultados = models.BooleanField(default=True, help_text="Mostrar resultados al finalizar")
    mostrar_respuestas_correctas = models.BooleanField(default=False, help_text="Mostrar respuestas correctas al finalizar")
    puntaje_total = models.FloatField(default=0, help_text="Puntaje total del examen")
    ponderacion_curso = models.FloatField(default=0.0, validators=[MinValueValidator(0.0), MaxValueValidator(100.0)], help_text="Porcentaje que vale en el curso")
    nota_minima_aprobacion = models.FloatField(default=3.0, validators=[MinValueValidator(0.0), MaxValueValidator(5.0)], help_text="Nota mínima para aprobar")
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='borrador')
    creado_por = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='examenes_creados')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    orden_aleatorio_preguntas = models.BooleanField(default=False, help_text="Mostrar preguntas en orden aleatorio")
    orden_aleatorio_opciones = models.BooleanField(default=False, help_text="Mostrar opciones en orden aleatorio")
    password_acceso = models.CharField(max_length=50, blank=True, null=True, help_text="Contraseña para acceder al examen")
    
    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Examen'
        verbose_name_plural = 'Exámenes'
    
    def __str__(self):
        return f"{self.get_tipo_examen_display()} - {self.titulo} ({self.curso.nombre})"
    
    def esta_activo(self):
        """Verifica si el examen está en periodo activo"""
        ahora = timezone.now()
        return self.fecha_inicio <= ahora <= self.fecha_fin and self.estado == 'activo'
    
    def calcular_puntaje_total(self):
        """Calcula el puntaje total basado en las preguntas"""
        from django.db.models import Sum
        total = self.preguntas.aggregate(Sum('puntaje'))['puntaje__sum'] or 0
        self.puntaje_total = total
        self.save()
        return total
    
    def puede_ser_tomado_por(self, estudiante):
        """Verifica si un estudiante puede tomar el examen"""
        if not self.esta_activo():
            return False, "El examen no está activo"
        if not Inscripcion.objects.filter(estudiante=estudiante, curso=self.curso, estado='activa').exists():
            return False, "No estás inscrito en este curso"
        intentos_realizados = IntentoExamen.objects.filter(examen=self, estudiante=estudiante).count()
        if intentos_realizados >= self.intentos_permitidos:
            return False, f"Has agotado tus {self.intentos_permitidos} intentos"
        return True, "Puede tomar el examen"

class PreguntaExamen(models.Model):
    """Preguntas del examen"""
    TIPO_PREGUNTA_CHOICES = [
        ('seleccion_simple', 'Selección Múltiple (Una respuesta)'),
        ('seleccion_multiple', 'Selección Múltiple (Varias respuestas)'),
        ('verdadero_falso', 'Verdadero/Falso'),
        ('respuesta_corta', 'Respuesta Corta'),
        ('ensayo', 'Ensayo/Desarrollo'),
        ('completar', 'Completar Espacios'),
        ('emparejamiento', 'Emparejamiento'),
        ('ordenar', 'Ordenar Elementos'),
    ]
    
    examen = models.ForeignKey(Examen, on_delete=models.CASCADE, related_name='preguntas')
    orden = models.PositiveIntegerField(help_text="Orden de la pregunta en el examen")
    titulo = models.CharField(max_length=300, help_text="Enunciado de la pregunta")
    descripcion = models.TextField(blank=True, null=True, help_text="Descripción adicional o contexto")
    tipo_pregunta = models.CharField(max_length=30, choices=TIPO_PREGUNTA_CHOICES, default='seleccion_simple')
    puntaje = models.FloatField(default=1.0, validators=[MinValueValidator(0.1)], help_text="Puntaje de la pregunta")
    puntaje_parcial = models.BooleanField(default=False, help_text="Permite puntaje parcial en preguntas múltiples")
    imagen = models.ImageField(upload_to='examenes/preguntas/', blank=True, null=True)
    audio = models.FileField(upload_to='examenes/audio/', blank=True, null=True)
    video_url = models.URLField(blank=True, null=True, help_text="URL de video de referencia")
    obligatoria = models.BooleanField(default=True, help_text="Pregunta obligatoria")
    tiempo_limite_segundos = models.PositiveIntegerField(null=True, blank=True, help_text="Tiempo límite para esta pregunta")
    explicacion_correcta = models.TextField(blank=True, null=True, help_text="Explicación cuando se responde correctamente")
    explicacion_incorrecta = models.TextField(blank=True, null=True, help_text="Explicación cuando se responde incorrectamente")
    pregunta_banco = models.ForeignKey(BancoPreguntas, on_delete=models.SET_NULL, null=True, blank=True, related_name='instancias_en_examenes')
    es_del_banco = models.BooleanField(default=False, help_text="True si fue agregada desde banco de preguntas")
    
    
    class Meta:
        ordering = ['examen', 'orden']
        verbose_name = 'Pregunta de Examen'
        verbose_name_plural = 'Preguntas de Examen'
        unique_together = ['examen', 'orden']
    
    def __str__(self):
        return f"P{self.orden}: {self.titulo[:50]}..."

class OpcionRespuesta(models.Model):
    """Opciones de respuesta para preguntas de selección múltiple"""
    pregunta = models.ForeignKey(PreguntaExamen, on_delete=models.CASCADE, related_name='opciones')
    texto = models.TextField(help_text="Texto de la opción de respuesta")
    es_correcta = models.BooleanField(default=False, help_text="Marca si esta opción es correcta")
    orden = models.PositiveIntegerField(help_text="Orden de la opción")
    puntaje_parcial = models.FloatField(default=0, help_text="Puntaje parcial si aplica")
    opcion_banco = models.ForeignKey(OpcionBancoPreguntas, on_delete=models.SET_NULL, null=True, blank=True,related_name='instancias')
    
    class Meta:
        ordering = ['pregunta', 'orden']
        verbose_name = 'Opción de Respuesta'
        verbose_name_plural = 'Opciones de Respuesta'
        unique_together = ['pregunta', 'orden']
    
    def __str__(self):
        return f"{self.pregunta.titulo[:30]}... - Opción {self.orden}"

class IntentoExamen(models.Model):
    """Intento individual de un estudiante en un examen"""
    ESTADO_CHOICES = [
        ('iniciado', 'Iniciado'),
        ('en_progreso', 'En Progreso'),
        ('finalizado', 'Finalizado'),
        ('tiempo_agotado', 'Tiempo Agotado'),
        ('cancelado', 'Cancelado'),
        ('calificado', 'Calificado'),
    ]
    
    examen = models.ForeignKey(Examen, on_delete=models.CASCADE, related_name='intentos')
    estudiante = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='intentos_examen')
    numero_intento = models.PositiveIntegerField(help_text="Número del intento (1, 2, 3...)")
    fecha_inicio = models.DateTimeField(auto_now_add=True)
    fecha_finalizacion = models.DateTimeField(null=True, blank=True)
    tiempo_total_segundos = models.PositiveIntegerField(null=True, blank=True)
    puntaje_obtenido = models.FloatField(default=0, help_text="Puntaje total obtenido")
    puntaje_maximo = models.FloatField(help_text="Puntaje máximo posible", default=0)
    nota_final = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0.0), MaxValueValidator(5.0)])
    porcentaje = models.FloatField(null=True, blank=True, help_text="Porcentaje obtenido")
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='iniciado')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    calificado_manualmente = models.BooleanField(default=False)
    calificado_por = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='examenes_calificados')
    fecha_calificacion = models.DateTimeField(null=True, blank=True)
    comentarios_docente = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-fecha_inicio']
        verbose_name = 'Intento de Examen'
        verbose_name_plural = 'Intentos de Examen'
        unique_together = ['examen', 'estudiante', 'numero_intento']
    
    def __str__(self):
        return f"{self.estudiante.nombres} - {self.examen.titulo} (Intento {self.numero_intento})"
    
    def calcular_calificacion(self):
        """Calcula la calificación final del intento"""
        if self.estado not in ['finalizado', 'tiempo_agotado', 'calificado']:
            return
        total_puntaje = 0
        respuestas = self.respuestas.select_related('pregunta')
        for respuesta in respuestas:
            total_puntaje += respuesta.calcular_puntaje()
        self.puntaje_obtenido = total_puntaje
        self.puntaje_maximo = self.examen.puntaje_total
        if self.puntaje_maximo > 0:
            self.porcentaje = (self.puntaje_obtenido / self.puntaje_maximo) * 100
            self.nota_final = (self.puntaje_obtenido / self.puntaje_maximo) * 5.0
        self.save()
    
    def finalizar_intento(self):
        """Finaliza el intento y calcula la calificación"""
        self.fecha_finalizacion = timezone.now()
        self.estado = 'finalizado'
        if self.fecha_inicio and self.fecha_finalizacion:
            tiempo_transcurrido = self.fecha_finalizacion - self.fecha_inicio
            self.tiempo_total_segundos = int(tiempo_transcurrido.total_seconds())
        self.save()
        self.calcular_calificacion()

class RespuestaEstudiante(models.Model):
    """Respuestas de los estudiantes a las preguntas del examen"""
    intento = models.ForeignKey(IntentoExamen, on_delete=models.CASCADE, related_name='respuestas')
    pregunta = models.ForeignKey(PreguntaExamen, on_delete=models.CASCADE)
    opciones_seleccionadas = models.ManyToManyField(OpcionRespuesta, blank=True, help_text="Para preguntas de selección múltiple")
    respuesta_texto = models.TextField(blank=True, null=True, help_text="Para preguntas abiertas")
    respuesta_booleana = models.BooleanField(null=True, blank=True, help_text="Para preguntas verdadero/falso")
    puntaje_obtenido = models.FloatField(default=0)
    es_correcta = models.BooleanField(null=True, blank=True)
    calificada_manualmente = models.BooleanField(default=False)
    fecha_respuesta = models.DateTimeField(auto_now_add=True)
    tiempo_respuesta_segundos = models.PositiveIntegerField(null=True, blank=True)
    
    class Meta:
        verbose_name = 'Respuesta de Estudiante'
        verbose_name_plural = 'Respuestas de Estudiantes'
        unique_together = ['intento', 'pregunta']
    
    def __str__(self):
        return f"{self.intento.estudiante.nombres} - {self.pregunta.titulo[:30]}..."
    
    def calcular_puntaje(self):
        """Calcula el puntaje obtenido según el tipo de pregunta"""
        if self.pregunta.tipo_pregunta in ['seleccion_simple', 'seleccion_multiple']:
            return self._calcular_puntaje_seleccion()
        if self.pregunta.tipo_pregunta == 'verdadero_falso':
            return self._calcular_puntaje_verdadero_falso()
        return self.puntaje_obtenido if self.calificada_manualmente else 0
    
    def _calcular_puntaje_seleccion(self):
        opciones_correctas = self.pregunta.opciones.filter(es_correcta=True)
        opciones_seleccionadas = self.opciones_seleccionadas.all()
        if self.pregunta.tipo_pregunta == 'seleccion_simple':
            if opciones_seleccionadas.count() == 1:
                opcion = opciones_seleccionadas.first()
                return self.pregunta.puntaje if opcion and opcion.es_correcta else 0
        elif self.pregunta.tipo_pregunta == 'seleccion_multiple':
            if self.pregunta.puntaje_parcial:
                total_correctas = opciones_correctas.count()
                correctas_seleccionadas = opciones_seleccionadas.filter(es_correcta=True).count()
                incorrectas_seleccionadas = opciones_seleccionadas.filter(es_correcta=False).count()
                if total_correctas > 0:
                    puntaje = (correctas_seleccionadas / total_correctas) * self.pregunta.puntaje
                    puntaje -= (incorrectas_seleccionadas * 0.1)
                    return max(0, puntaje)
            else:
                correctas_ids = set(opciones_correctas.values_list('id', flat=True))
                seleccionadas_ids = set(opciones_seleccionadas.values_list('id', flat=True))
                return self.pregunta.puntaje if correctas_ids == seleccionadas_ids else 0
        return 0
    
    def _calcular_puntaje_verdadero_falso(self):
        opcion_correcta = self.pregunta.opciones.filter(es_correcta=True).first()
        if opcion_correcta:
            respuesta_correcta = opcion_correcta.texto.lower() in ['verdadero', 'true', 'sí', 'si']
            if self.respuesta_booleana == respuesta_correcta:
                return self.pregunta.puntaje
        return 0


# ------------------------------
# Comunicación y Notificaciones
# ------------------------------
class Notificacion(models.Model):
    TIPO_CHOICES = [
        ('actividad', 'Nueva Actividad'),
        ('calificacion', 'Calificación Recibida'),
        ('credito', 'Crédito Educativo'),
        ('mensaje', 'Mensaje'),
        ('sistema', 'Sistema'),
        ('recordatorio', 'Recordatorio'),
        ('inscripcion', 'Inscripción'),
    ]
    
    usuario = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='notificaciones')
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    titulo = models.CharField(max_length=200)
    mensaje = models.TextField()
    url = models.CharField(max_length=500, blank=True, null=True, help_text="URL de redirección")
    leida = models.BooleanField(default=False)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_lectura = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Notificación'
        verbose_name_plural = 'Notificaciones'
    
    def __str__(self):
        return f"{self.usuario.nombres} - {self.titulo}"
    
    def marcar_como_leida(self):
        """Marca la notificación como leída"""
        if not self.leida:
            self.leida = True
            self.fecha_lectura = timezone.now()
            self.save()

class NotificacionEmail(models.Model):
    """Registro de notificaciones por correo electrónico"""
    TIPO_CHOICES = [
        ('inscripcion_aprobada', 'Inscripción Aprobada'),
        ('inscripcion_rechazada', 'Inscripción Rechazada'),
        ('actividad_calificada', 'Actividad Calificada'),
        ('actividad_proxima_vencer', 'Actividad Próxima a Vencer'),
        ('credito_aprobado', 'Crédito Aprobado'),
        ('credito_desembolsado', 'Crédito Desembolsado'),
        ('cuota_proxima_vencer', 'Cuota Próxima a Vencer'),
        ('cuota_vencida', 'Cuota Vencida'),
        ('credito_en_mora', 'Crédito en Mora'),
        ('documento_generado', 'Documento Generado'),
        ('curso_finalizado', 'Curso Finalizado'),
        ('otro', 'Otro'),
    ]
    
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('enviado', 'Enviado'),
        ('error', 'Error'),
        ('cancelado', 'Cancelado'),
    ]
    
    destinatario = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='emails_recibidos')
    tipo = models.CharField(max_length=30, choices=TIPO_CHOICES)
    asunto = models.CharField(max_length=200)
    mensaje = models.TextField()
    datos_adicionales = models.JSONField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_envio = models.DateTimeField(null=True, blank=True)
    intentos_envio = models.PositiveIntegerField(default=0)
    error_mensaje = models.TextField(blank=True, null=True)
    prioridad = models.PositiveIntegerField(default=5, validators=[MinValueValidator(1), MaxValueValidator(10)], help_text="1=Máxima, 10=Mínima")
    
    class Meta:
        ordering = ['prioridad', '-fecha_creacion']
        verbose_name = 'Notificación por Email'
        verbose_name_plural = 'Notificaciones por Email'
    
    def __str__(self):
        return f"{self.get_tipo_display()} - {self.destinatario.email}"
    
    def enviar(self):
        """Envía el correo electrónico"""
        from django.core.mail import send_mail
        from django.conf import settings
        
        try:
            send_mail(
                subject=self.asunto,
                message=self.mensaje,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[self.destinatario.email],
                fail_silently=False,
            )
            self.estado = 'enviado'
            self.fecha_envio = timezone.now()
            self.save()
            return True
        except Exception as e:
            self.estado = 'error'
            self.error_mensaje = str(e)
            self.intentos_envio += 1
            self.save()
            return False

class Mensaje(models.Model):
    remitente = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='mensajes_enviados')
    destinatario = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='mensajes_recibidos')
    asunto = models.CharField(max_length=200)
    contenido = models.TextField()
    fecha_envio = models.DateTimeField(auto_now_add=True)
    leido = models.BooleanField(default=False)
    fecha_lectura = models.DateTimeField(null=True, blank=True)
    archivo_adjunto = models.FileField(upload_to='mensajes/', blank=True, null=True)
    mensaje_padre = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='respuestas')
    
    class Meta:
        ordering = ['-fecha_envio']
        verbose_name = 'Mensaje'
        verbose_name_plural = 'Mensajes'
    
    def __str__(self):
        return f"De {self.remitente.nombres} a {self.destinatario.nombres}: {self.asunto}"

# ------------------------------
# Creditos Educativos
# ------------------------------
ESTADO_CREDITO = [
    ("solicitado", "Solicitado"),
    ("en_estudio", "En Estudio"),
    ("aprobado", "Aprobado"),
    ("rechazado", "Rechazado"),
    ("legalizado", "Legalizado"),
    ("desembolsado", "Desembolsado"),
    ("en_pago", "En Pago"),
    ("pagado", "Pagado"),
    ("vencido", "Vencido"),
    ("cancelado", "Cancelado por Usuario"),
]

class CreditoEducativo(models.Model):
    """Modelo actualizado con intereses, mora, negociación y cancelación"""
    usuario = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='creditos')
    monto_solicitado = models.DecimalField(max_digits=12, decimal_places=2)
    monto_aprobado = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    capacidad_pago = models.DecimalField(max_digits=12, decimal_places=2)
    tasa_interes = models.FloatField(validators=[MinValueValidator(0.0), MaxValueValidator(100.0)], help_text="Tasa de interés anual (%)")
    tasa_mora = models.FloatField(default=2.0, validators=[MinValueValidator(0.0), MaxValueValidator(100.0)], help_text="Tasa de interés por mora mensual (%)")
    plazo_meses = models.PositiveIntegerField(default=12, help_text="Plazo en meses")
    plazo_negociado = models.PositiveIntegerField(null=True, blank=True, help_text="Plazo negociado por el estudiante")
    tasa_negociada = models.FloatField(null=True, blank=True, help_text="Tasa negociada (debe ser aprobada por admin)")
    negociacion_aprobada = models.BooleanField(default=False)
    negociacion_rechazada = models.BooleanField(default=False)
    comentarios_negociacion = models.TextField(blank=True, null=True)
    estado = models.CharField(max_length=30, choices=ESTADO_CREDITO, default="solicitado")
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    fecha_aprobacion = models.DateTimeField(null=True, blank=True)
    fecha_desembolso = models.DateTimeField(null=True, blank=True)
    cancelado_por_usuario = models.BooleanField(default=False)
    fecha_cancelacion = models.DateTimeField(null=True, blank=True)
    motivo_cancelacion = models.TextField(blank=True, null=True)
    documento_identidad = models.FileField(upload_to='creditos/documentos/', blank=True, null=True)
    certificado_estudios = models.FileField(upload_to='creditos/documentos/', blank=True, null=True)
    comprobante_ingresos = models.FileField(upload_to='creditos/documentos/', blank=True, null=True)
    evaluado_por = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='creditos_evaluados', limit_choices_to={'rol': 'admin'})
    comentarios_evaluacion = models.TextField(blank=True, null=True)
    telefono_contacto = models.CharField(max_length=20, blank=True, null=True)
    direccion = models.TextField(blank=True, null=True)
    notificacion_aprobacion_enviada = models.BooleanField(default=False)
    notificacion_desembolso_enviada = models.BooleanField(default=False)
    notificacion_vencimiento_enviada = models.BooleanField(default=False)
    fecha_limite_pago = models.DateField(null=True, blank=True, help_text="Fecha límite para realizar el primer pago")
    alertas_enviadas = models.PositiveIntegerField(default=0, help_text="Contador de alertas enviadas")
    ultima_alerta_enviada = models.DateTimeField(null=True, blank=True)
    sancionado = models.BooleanField(default=False, help_text="Usuario sancionado por mora")
    fecha_sancion = models.DateTimeField(null=True, blank=True)
    motivo_sancion = models.TextField(blank=True, null=True)
    interes_acumulado_mora = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Interés total acumulado por mora")
    puede_negociar = models.BooleanField(default=True, help_text="Si puede negociar términos")
    rechazado_por_usuario = models.BooleanField(default=False, help_text="Usuario rechazó el crédito")
    fecha_rechazo_usuario = models.DateTimeField(null=True, blank=True)
    razon_rechazo_usuario = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-fecha_solicitud']
        verbose_name = 'Crédito Educativo'
        verbose_name_plural = 'Créditos Educativos'
    
    def __str__(self):
        return f"{self.usuario.nombres} {self.usuario.apellidos} - ${self.monto_solicitado}"
    
    def calcular_cuota_mensual(self, usar_negociado=False):
        """Calcula la cuota mensual aproximada"""
        monto = float(self.monto_aprobado) if self.monto_aprobado else 0
        
        if usar_negociado and self.negociacion_aprobada:
            plazo = self.plazo_negociado or self.plazo_meses
            tasa = self.tasa_negociada or self.tasa_interes
        else:
            plazo = self.plazo_meses
            tasa = self.tasa_interes
        
        if monto > 0 and plazo > 0:
            tasa_mensual = tasa / 100 / 12
            if tasa_mensual > 0:
                cuota = monto * (tasa_mensual * (1 + tasa_mensual)**plazo) / ((1 + tasa_mensual)**plazo - 1)
            else:
                cuota = monto / plazo
            return round(cuota, 2)
        return 0
    
    def cancelar_credito(self, motivo=""):
        """Permite al usuario cancelar el crédito antes del desembolso"""
        if self.estado in ['solicitado', 'en_estudio', 'aprobado']:
            self.estado = 'cancelado'
            self.cancelado_por_usuario = True
            self.fecha_cancelacion = timezone.now()
            self.motivo_cancelacion = motivo
            self.save()
            return True
        return False
    
    def rechazar_credito(self, razon="No necesito el crédito"):
        """Permite al usuario rechazar el crédito aprobado"""
        if self.estado == 'aprobado':
            self.estado = 'cancelado'
            self.rechazado_por_usuario = True
            self.fecha_rechazo_usuario = timezone.now()
            self.razon_rechazo_usuario = razon
            self.save()
            return True
        return False
    
    def sancionar_por_mora(self, admin_user, motivo="Mora en pagos"):
        """Sanciona al usuario por mora"""
        self.sancionado = True
        self.fecha_sancion = timezone.now()
        self.motivo_sancion = motivo
        self.puede_negociar = False
        self.save()
        Notificacion.objects.create(
            usuario=self.usuario,
            tipo='credito',
            titulo='Cuenta Sancionada',
            mensaje=f'Tu cuenta ha sido sancionada por: {motivo}',
        )
    
    def enviar_alerta_pago(self):
        """Envía alerta de pago próximo a vencer"""
        self.alertas_enviadas += 1
        self.ultima_alerta_enviada = timezone.now()
        self.save()
        NotificacionEmail.objects.create(
            destinatario=self.usuario,
            tipo='cuota_proxima_vencer',
            asunto='Recordatorio de Pago - Crédito Kentur',
            mensaje='Tienes una cuota próxima a vencer. Por favor realiza tu pago a tiempo.',
            prioridad=3
        )
    
    def tiene_cuotas_vencidas(self):
        """Verifica si tiene cuotas vencidas"""
        return self.cuotas.filter(estado='vencida').exists() or self.cuotas.filter(estado='en_mora').exists()

class NegociacionCredito(models.Model):
    """Modelo para negociaciones de términos de crédito"""
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente Revisión'),
        ('en_revision', 'En Revisión'),
        ('aprobada', 'Aprobada'),
        ('rechazada', 'Rechazada'),
        ('contrapropuesta', 'Contrapropuesta Admin'),
        ('aceptada_estudiante', 'Aceptada por Estudiante'),
        ('rechazada_estudiante', 'Rechazada por Estudiante'),
    ]
    
    credito = models.ForeignKey(CreditoEducativo, on_delete=models.CASCADE, related_name='negociaciones')
    plazo_propuesto = models.PositiveIntegerField(help_text="Plazo en meses propuesto por el estudiante")
    tasa_propuesta = models.FloatField(null=True, blank=True, help_text="Tasa propuesta por el estudiante")
    justificacion_estudiante = models.TextField(help_text="Justificación del estudiante para la negociación")
    plazo_contrapropuesta = models.PositiveIntegerField(null=True, blank=True)
    tasa_contrapropuesta = models.FloatField(null=True, blank=True)
    comentarios_admin = models.TextField(blank=True, null=True)
    plazo_final = models.PositiveIntegerField(null=True, blank=True)
    tasa_final = models.FloatField(null=True, blank=True)
    estado = models.CharField(max_length=25, choices=ESTADO_CHOICES, default='pendiente')
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    fecha_respuesta_admin = models.DateTimeField(null=True, blank=True)
    fecha_respuesta_estudiante = models.DateTimeField(null=True, blank=True)
    revisada_por = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='negociaciones_revisadas')
    tasa_minima_permitida = models.FloatField(null=True, blank=True)
    tasa_maxima_permitida = models.FloatField(null=True, blank=True)
    plazo_maximo_permitido = models.PositiveIntegerField(null=True, blank=True)
    
    class Meta:
        ordering = ['-fecha_solicitud']
        verbose_name = 'Negociación de Crédito'
        verbose_name_plural = 'Negociaciones de Créditos'
    
    def __str__(self):
        return f"Negociación {self.credito.usuario.nombres} - {self.get_estado_display()}"
    
    def hacer_contrapropuesta(self, admin_user, plazo, tasa, comentarios=""):
        """Admin hace contrapropuesta"""
        self.estado = 'contrapropuesta'
        self.plazo_contrapropuesta = plazo
        self.tasa_contrapropuesta = tasa
        self.comentarios_admin = comentarios
        self.fecha_respuesta_admin = timezone.now()
        self.revisada_por = admin_user
        self.save()
        NotificacionEmail.objects.create(
            destinatario=self.credito.usuario,
            tipo='otro',
            asunto='Contrapropuesta de Negociación - Crédito Kentur',
            mensaje='Hemos revisado tu solicitud de negociación y tenemos una contrapropuesta.',
            prioridad=2
        )
    
    def aceptar_estudiante(self):
        """Estudiante acepta la contrapropuesta"""
        self.estado = 'aceptada_estudiante'
        self.fecha_respuesta_estudiante = timezone.now()
        self.plazo_final = self.plazo_contrapropuesta
        self.tasa_final = self.tasa_contrapropuesta
        self.save()
        credito = self.credito
        credito.plazo_negociado = self.plazo_final
        credito.tasa_negociada = self.tasa_final
        credito.negociacion_aprobada = True
        credito.save()
    
    def rechazar_estudiante(self):
        """Estudiante rechaza la contrapropuesta"""
        self.estado = 'rechazada_estudiante'
        self.fecha_respuesta_estudiante = timezone.now()
        self.save()

class Cuota(models.Model):
    """Modelo actualizado con cálculo de mora mejorado y alertas"""
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('pagada', 'Pagada'),
        ('vencida', 'Vencida'),
        ('en_mora', 'En Mora'),
    ]
    
    credito = models.ForeignKey(CreditoEducativo, on_delete=models.CASCADE, related_name="cuotas")
    numero = models.PositiveIntegerField()
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    fecha_vencimiento = models.DateField()
    fecha_pago = models.DateField(blank=True, null=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    dias_mora = models.PositiveIntegerField(default=0)
    valor_mora = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    interes_mora = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Interés acumulado por mora")
    valor_pagado = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    metodo_pago = models.CharField(max_length=50, blank=True, null=True)
    alerta_vencimiento_enviada = models.BooleanField(default=False)
    alerta_mora_enviada = models.BooleanField(default=False)
    fecha_ultima_alerta = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['credito', 'numero']
        verbose_name = 'Cuota'
        verbose_name_plural = 'Cuotas'
        unique_together = ['credito', 'numero']
    
    def __str__(self):
        return f"Cuota #{self.numero} - {self.credito.usuario.nombres}"
    
    @property
    def pagada(self):
        """Compatibilidad con código existente"""
        return self.estado == 'pagada'
    
    def calcular_mora(self):
        """Calcula el valor de mora si aplica"""
        if self.estado != 'pagada' and timezone.now().date() > self.fecha_vencimiento:
            self.dias_mora = (timezone.now().date() - self.fecha_vencimiento).days
            tasa_mora_mensual = self.credito.tasa_mora / 100
            meses_mora = self.dias_mora / 30
            self.interes_mora = float(self.valor) * tasa_mora_mensual * meses_mora
            self.valor_mora = self.interes_mora
            if self.dias_mora > 0:
                self.estado = 'en_mora' if self.dias_mora > 30 else 'vencida'
            self.save()
            return self.valor_mora
        return 0
    
    def esta_proxima_a_vencer(self, dias=7):
        """Verifica si está próxima a vencer en X días"""
        if self.estado == 'pendiente':
            dias_restantes = (self.fecha_vencimiento - timezone.now().date()).days
            return 0 < dias_restantes <= dias
        return False
    
    def necesita_alerta_vencimiento(self):
        """Verifica si necesita enviar alerta de vencimiento"""
        config = ConfiguracionSistema.get_config()
        dias_alerta = config.dias_alerta_cuota
        if self.estado == 'pendiente' and not self.alerta_vencimiento_enviada:
            dias_restantes = (self.fecha_vencimiento - timezone.now().date()).days
            return 0 < dias_restantes <= dias_alerta
        return False
    
    def marcar_alerta_enviada(self, tipo='vencimiento'):
        """Marca que se envió la alerta"""
        if tipo == 'vencimiento':
            self.alerta_vencimiento_enviada = True
        elif tipo == 'mora':
            self.alerta_mora_enviada = True
        self.fecha_ultima_alerta = timezone.now()
        self.save()

class ComprobantePago(models.Model):
    cuota = models.ForeignKey(Cuota, on_delete=models.CASCADE)
    imagen = models.ImageField(upload_to='comprobantes/')
    fecha_envio = models.DateTimeField(auto_now_add=True)
    aprobado = models.BooleanField(default=False)

class SeguimientoPago(models.Model):
    """Seguimiento detallado de pagos de créditos"""
    TIPO_PAGO_CHOICES = [
        ('cuota_regular', 'Cuota Regular'),
        ('pago_anticipado', 'Pago Anticipado'),
        ('pago_mora', 'Pago de Mora'),
        ('liquidacion_total', 'Liquidación Total'),
        ('pago_parcial', 'Pago Parcial'),
    ]
    
    METODO_PAGO_CHOICES = [
        ('transferencia', 'Transferencia Bancaria'),
        ('nequi', 'Nequi'),
        ('daviplata', 'Daviplata'),
        ('efectivo', 'Efectivo'),
        ('consignacion', 'Consignación'),
        ('otro', 'Otro'),
    ]
    
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente Verificación'),
        ('verificado', 'Verificado'),
        ('rechazado', 'Rechazado'),
    ]
    
    credito = models.ForeignKey(CreditoEducativo, on_delete=models.CASCADE, related_name='seguimientos_pago')
    cuota = models.ForeignKey(Cuota, on_delete=models.CASCADE, null=True, blank=True, related_name='seguimientos')
    tipo_pago = models.CharField(max_length=20, choices=TIPO_PAGO_CHOICES, default='cuota_regular')
    valor_pagado = models.DecimalField(max_digits=12, decimal_places=2)
    metodo_pago = models.CharField(max_length=20, choices=METODO_PAGO_CHOICES, default='transferencia')
    referencia_pago = models.CharField(max_length=100, blank=True, null=True)
    fecha_pago_reportada = models.DateTimeField(help_text="Fecha reportada por el usuario")
    fecha_pago_real = models.DateTimeField(null=True, blank=True, help_text="Fecha real del pago verificada")
    comprobante = models.FileField(upload_to='pagos/comprobantes/', blank=True, null=True)
    estado_verificacion = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    verificado_por = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='pagos_verificados')
    fecha_verificacion = models.DateTimeField(null=True, blank=True)
    observaciones = models.TextField(blank=True, null=True)
    banco_origen = models.CharField(max_length=100, blank=True, null=True)
    numero_cuenta_origen = models.CharField(max_length=50, blank=True, null=True)
    titular_cuenta = models.CharField(max_length=200, blank=True, null=True)
    
    class Meta:
        ordering = ['-fecha_pago_reportada']
        verbose_name = 'Seguimiento de Pago'
        verbose_name_plural = 'Seguimientos de Pagos'
    
    def __str__(self):
        return f"Pago {self.get_tipo_pago_display()} - {self.credito.usuario.nombres} - ${self.valor_pagado}"
    
    def verificar_pago(self, admin_user, fecha_real=None, observaciones=""):
        """Verifica el pago como válido"""
        self.estado_verificacion = 'verificado'
        self.verificado_por = admin_user
        self.fecha_verificacion = timezone.now()
        self.fecha_pago_real = fecha_real or self.fecha_pago_reportada
        self.observaciones = observaciones
        self.save()
        if self.cuota:
            self.cuota.estado = 'pagada'
            self.cuota.fecha_pago = self.fecha_pago_real.date()
            self.cuota.valor_pagado = self.valor_pagado
            self.cuota.metodo_pago = self.get_metodo_pago_display()
            self.cuota.save()
        NotificacionEmail.objects.create(
            destinatario=self.credito.usuario,
            tipo='cuota_proxima_vencer',
            asunto='Pago Verificado - Crédito Kentur',
            mensaje=f'Tu pago de ${self.valor_pagado} ha sido verificado exitosamente.',
            prioridad=4
        )
    
    def rechazar_pago(self, admin_user, motivo="Comprobante inválido"):
        """Rechaza el pago"""
        self.estado_verificacion = 'rechazado'
        self.verificado_por = admin_user
        self.fecha_verificacion = timezone.now()
        self.observaciones = motivo
        self.save()
        NotificacionEmail.objects.create(
            destinatario=self.credito.usuario,
            tipo='otro',
            asunto='Pago Rechazado - Crédito Kentur',
            mensaje=f'Tu pago reportado ha sido rechazado. Motivo: {motivo}',
            prioridad=2
        )

# ------------------------------
# Simulador y Estado de Cuenta
# ------------------------------
class SimulacionCredito(models.Model):
    usuario = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    cuotas = models.PositiveIntegerField()
    tasa_interes = models.FloatField(validators=[MinValueValidator(0.0), MaxValueValidator(100.0)])
    cuota_mensual_aprox = models.DecimalField(max_digits=12, decimal_places=2)
    fecha_simulacion = models.DateTimeField(auto_now_add=True)

class EstadoCuenta(models.Model):
    usuario = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    saldo_pendiente = models.DecimalField(max_digits=12, decimal_places=2)
    estado = models.CharField(max_length=100, choices=[('al_dia', 'Al dia'), ('atrasado', 'Atrasado')])
    fecha_actualizacion = models.DateTimeField(auto_now=True)

# ------------------------------
# Investigación y Recursos
# ------------------------------
class Investigacion(models.Model):
    ESTADO_CHOICES = [
        ('borrador', 'Borrador'),
        ('en_revision', 'En Revisión'),
        ('publicada', 'Publicada'),
        ('rechazada', 'Rechazada'),
    ]
    
    AREA_CHOICES = [
        ('educacion', 'Educación'),
        ('tecnologia', 'Tecnología'),
        ('ciencias_sociales', 'Ciencias Sociales'),
        ('ciencias_naturales', 'Ciencias Naturales'),
        ('matematicas', 'Matemáticas'),
        ('artes', 'Artes y Humanidades'),
        ('otra', 'Otra'),
    ]
    
    titulo = models.CharField(max_length=200)
    resumen = models.TextField()
    autor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='investigaciones')
    coautores = models.ManyToManyField(CustomUser, blank=True, related_name='investigaciones_coautor')
    documento = models.FileField(upload_to='investigaciones/')
    area = models.CharField(max_length=30, choices=AREA_CHOICES, default='otra')
    palabras_clave = models.CharField(max_length=500, help_text="Separadas por comas")
    fecha_publicacion = models.DateField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='borrador')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    descargas = models.PositiveIntegerField(default=0)
    revisada_por = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='investigaciones_revisadas', limit_choices_to={'rol': 'admin'})
    comentarios_revision = models.TextField(blank=True, null=True)
    fecha_revision = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Investigación'
        verbose_name_plural = 'Investigaciones'
    
    def __str__(self):
        return f"{self.titulo} - {self.autor.nombres} {self.autor.apellidos}"
    
    @property
    def publicada(self):
        """Compatibilidad con código existente"""
        return self.estado == 'publicada'

class Herramienta(models.Model):
    TIPO_CHOICES = [
        ('emocional', 'Apoyo Emocional'),
        ('pedagogica', 'Pedagógica'),
        ('comunitaria', 'Comunitaria'),
        ('tecnologica', 'Tecnológica'),
        ('financiera', 'Financiera'),
    ]
    
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField()
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    url = models.URLField(blank=True, null=True, help_text="Enlace externo a la herramienta")
    icono = models.CharField(max_length=50, default='fas fa-tools', help_text="Clase CSS del icono FontAwesome")
    imagen = models.ImageField(upload_to='herramientas/', blank=True, null=True)
    activa = models.BooleanField(default=True)
    orden = models.PositiveIntegerField(default=0)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    recomendada_para = models.ManyToManyField(CustomUser, blank=True, related_name='herramientas_recomendadas')
    
    class Meta:
        ordering = ['orden', 'nombre']
        verbose_name = 'Herramienta'
        verbose_name_plural = 'Herramientas'
    
    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_display()})"

class Alianza(models.Model):
    TIPO_CHOICES = [
        ('academica', 'Académica'),
        ('investigacion', 'Investigación'),
        ('practicas', 'Prácticas Profesionales'),
        ('intercambio', 'Intercambio Estudiantil'),
        ('financiera', 'Financiera'),
        ('otra', 'Otra'),
    ]
    
    ESTADO_CHOICES = [
        ('activa', 'Activa'),
        ('pendiente', 'Pendiente de Renovación'),
        ('vencida', 'Vencida'),
        ('cancelada', 'Cancelada'),
    ]
    
    institucion = models.CharField(max_length=200)
    descripcion = models.TextField()
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField(null=True, blank=True)
    documento = models.FileField(upload_to='alianzas/')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='activa')
    contacto_nombre = models.CharField(max_length=200, blank=True, null=True)
    contacto_email = models.EmailField(blank=True, null=True)
    contacto_telefono = models.CharField(max_length=20, blank=True, null=True)
    beneficiarios = models.ManyToManyField(CustomUser, blank=True, related_name='alianzas_beneficiario')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-fecha_inicio']
        verbose_name = 'Alianza'
        verbose_name_plural = 'Alianzas'
    
    def __str__(self):
        return f"{self.institucion} - {self.get_tipo_display()}"
    
    def esta_activa(self):
        """Verifica si la alianza está vigente"""
        if self.estado != 'activa':
            return False
        if self.fecha_fin:
            return timezone.now().date() <= self.fecha_fin
        return True

class Reporte(models.Model):
    usuario = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=100)
    contenido = models.TextField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)

# ------------------------------
# Configuración del Sistema
# ------------------------------
class ConfiguracionSistema(models.Model):
    """Configuraciones globales del sistema"""
    tasa_interes_default = models.FloatField(default=12.0, validators=[MinValueValidator(0.0), MaxValueValidator(100.0)], help_text="Tasa de interés anual por defecto (%)")
    tasa_mora_default = models.FloatField(default=2.0, validators=[MinValueValidator(0.0), MaxValueValidator(100.0)], help_text="Tasa de mora mensual por defecto (%)")
    dias_alerta_cuota = models.PositiveIntegerField(default=7, help_text="Días antes del vencimiento para enviar alerta de cuota")
    dias_alerta_actividad = models.PositiveIntegerField(default=3, help_text="Días antes del vencimiento para enviar alerta de actividad")
    dias_validez_codigo = models.PositiveIntegerField(default=30, help_text="Días de validez de los códigos de inscripción")
    permite_negociacion_creditos = models.BooleanField(default=True, help_text="Permite a los estudiantes negociar términos del crédito")
    tasa_minima_negociacion = models.FloatField(default=8.0, help_text="Tasa mínima permitida en negociaciones (%)")
    tasa_maxima_negociacion = models.FloatField(default=18.0, help_text="Tasa máxima permitida en negociaciones (%)")
    email_remitente = models.EmailField(default='noreply@kentur.com', help_text="Email remitente para notificaciones")
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    actualizado_por = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, limit_choices_to={'rol': 'admin'})
    
    class Meta:
        verbose_name = 'Configuración del Sistema'
        verbose_name_plural = 'Configuración del Sistema'
    
    def __str__(self):
        return "Configuración del Sistema"
    
    def save(self, *args, **kwargs):
        if not self.pk and ConfiguracionSistema.objects.exists():
            raise ValueError('Solo puede existir una configuración del sistema')
        return super().save(*args, **kwargs)
    
    @classmethod
    def get_config(cls):
        """Obtiene o crea la configuración del sistema"""
        config, created = cls.objects.get_or_create(pk=1)
        return config

# ------------------------------
# Recuperación de Contraseña
# ------------------------------
class PasswordResetToken(models.Model):
    """Modelo para tokens de recuperación de contraseña"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='password_reset_tokens')
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    
    class Meta:
        verbose_name = "Token de Recuperación"
        verbose_name_plural = "Tokens de Recuperación"
        ordering = ['-created_at']
    
    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)
    
    def is_valid(self):
        """Verifica si el token es válido"""
        return not self.used and timezone.now() < self.expires_at
    
    def mark_as_used(self):
        """Marca el token como usado"""
        self.used = True
        self.save()
    
    def __str__(self):
        return f"Token de {self.user.email} - {'Válido' if self.is_valid() else 'Expirado/Usado'}"
    
class AsignacionCurso(models.Model):
    """Asignación de cursos a docentes por el admin"""
    ESTADO_CHOICES = [
        ('asignado', 'Asignado'),
        ('activo', 'Activo'),
        ('finalizado', 'Finalizado'),
        ('cancelado', 'Cancelado'),
    ]
    
    docente = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'rol': 'docente'}, related_name='asignaciones_curso')
    curso = models.ForeignKey(Curso, on_delete=models.CASCADE, related_name='asignaciones')
    admin_asignador = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='cursos_asignados', limit_choices_to={'rol': 'admin'})
    fecha_asignacion = models.DateTimeField(auto_now_add=True)
    fecha_inicio_vigencia = models.DateField(null=True, blank=True)
    fecha_fin_vigencia = models.DateField(null=True, blank=True)
    
    # Configuración de inscripciones
    max_estudiantes = models.PositiveIntegerField(help_text="Máximo de estudiantes permitidos")
    codigos_generados = models.PositiveIntegerField(default=0, help_text="Total de códigos generados")
    codigos_usados = models.PositiveIntegerField(default=0, help_text="Códigos ya utilizados")
    
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='asignado')
    observaciones = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-fecha_asignacion']
        verbose_name = 'Asignación de Curso'
        verbose_name_plural = 'Asignaciones de Cursos'
        unique_together = ['docente', 'curso']
    
    def __str__(self):
        return f"{self.docente.nombres} - {self.curso.nombre}"
    
    def generar_codigos(self, cantidad):
        """Genera N códigos de inscripción únicos para este curso"""
        codigos_creados = []
        for i in range(cantidad):
            codigo = CodigoInscripcion.objects.create(
                curso=self.curso,
                estudiante=None,
                generado_por=self.admin_asignador,
                estado='activo',
                fecha_vencimiento=self.fecha_fin_vigencia or (timezone.now() + timedelta(days=30))
            )
            codigos_creados.append(codigo)
        
        self.codigos_generados += cantidad
        self.save()
        return codigos_creados
    
    def generar_codigo_adicional(self):
        """Genera un código adicional cuando se necesita"""
        if self.codigos_generados < self.max_estudiantes:
            codigo = CodigoInscripcion.objects.create(
                curso=self.curso,
                estudiante=None,
                generado_por=self.admin_asignador,
                estado='activo',
                fecha_vencimiento=self.fecha_fin_vigencia or (timezone.now() + timedelta(days=30))
            )
            self.codigos_generados += 1
            self.save()
            return codigo
        return None
    
    def codigos_disponibles(self):
        """Retorna los códigos sin usar"""
        return CodigoInscripcion.objects.filter(
            curso=self.curso,
            generado_por=self.admin_asignador,
            estado='activo'
        ).count()
    
    def porcentaje_inscripcion(self):
        """Calcula el porcentaje de inscripción"""
        if self.max_estudiantes == 0:
            return 0
        return (self.codigos_usados / self.max_estudiantes) * 100
