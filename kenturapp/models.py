from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid
from datetime import timedelta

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
    NIVEL_CHOICES = [
        ('basico', 'Basico'),
        ('intermedio', 'Intermedio'),
        ('avanzado', 'Avanzado'),
    ]
    
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True, null=True)
    codigo = models.CharField(max_length=20, unique=True)
    creditos = models.PositiveIntegerField(default=3)
    horas_semanales = models.PositiveIntegerField(default=4)
    nivel = models.CharField(max_length=20, choices=NIVEL_CHOICES, default='basico')
    docente = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'rol': 'docente'}, related_name='cursos_docente')
    estudiantes = models.ManyToManyField(CustomUser, related_name='cursos_estudiante', limit_choices_to={'rol': 'estudiante'}, blank=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Curso'
        verbose_name_plural = 'Cursos'

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"
    
    def get_nivel_display(self):
        return dict(self.NIVEL_CHOICES).get(self.nivel, self.nivel)

class Actividad(models.Model):
    curso = models.ForeignKey(Curso, on_delete=models.CASCADE, related_name='actividades')
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_entrega = models.DateField()
    archivo = models.FileField(upload_to='actividades/', blank=True, null=True)
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Actividad'
        verbose_name_plural = 'Actividades'

    def __str__(self):
        return f"{self.titulo} - {self.curso.nombre}"

class EntregaActividad(models.Model):
    actividad = models.ForeignKey(Actividad, on_delete=models.CASCADE)
    estudiante = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'rol': 'estudiante'})
    archivo_entregado = models.FileField(upload_to='entregas/')
    fecha_entrega = models.DateTimeField(auto_now_add=True)
    calificacion = models.FloatField(blank=True, null=True)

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
]

class CreditoEducativo(models.Model):
    usuario = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    monto_solicitado = models.DecimalField(max_digits=12, decimal_places=2)
    capacidad_pago = models.DecimalField(max_digits=12, decimal_places=2)
    tasa_interes = models.FloatField(validators=[MinValueValidator(0.0), MaxValueValidator(100.0)])
    estado = models.CharField(max_length=20, choices=ESTADO_CREDITO, default="solicitado")
    fecha_solicitud = models.DateTimeField(auto_now_add=True)

class Cuota(models.Model):
    credito = models.ForeignKey(CreditoEducativo, on_delete=models.CASCADE, related_name="cuotas")
    numero = models.PositiveIntegerField()
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    fecha_vencimiento = models.DateField()
    pagada = models.BooleanField(default=False)
    fecha_pago = models.DateField(blank=True, null=True)

class ComprobantePago(models.Model):
    cuota = models.ForeignKey(Cuota, on_delete=models.CASCADE)
    imagen = models.ImageField(upload_to='comprobantes/')
    fecha_envio = models.DateTimeField(auto_now_add=True)
    aprobado = models.BooleanField(default=False)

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
# Otros modelos previos
# ------------------------------
class Investigacion(models.Model):
    titulo = models.CharField(max_length=200)
    resumen = models.TextField()
    autor = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    documento = models.FileField(upload_to='investigaciones/')
    publicada = models.BooleanField(default=False)

class Herramienta(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField()
    tipo = models.CharField(max_length=50)  # Ej: emocional, pedagogica, comunitaria

class Alianza(models.Model):
    institucion = models.CharField(max_length=200)
    descripcion = models.TextField()
    tipo = models.CharField(max_length=100)
    fecha_inicio = models.DateField()
    documento = models.FileField(upload_to='alianzas/')

class Reporte(models.Model):
    usuario = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=100)
    contenido = models.TextField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)

# ------------------------------
# Recuperación de Contraseña
# ------------------------------
class PasswordResetToken(models.Model):
    """Modelo para tokens de recuperación de contraseña"""
    user = models.ForeignKey('CustomUser', on_delete=models.CASCADE, related_name='password_reset_tokens')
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
            self.expires_at = timezone.now() + timedelta(hours=24)  # Expira en 24 horas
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