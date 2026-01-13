"""
Script de Poblacion de Base de Datos - KENTUR
Ejecutable directamente: python populate_db.py
"""

import os
import sys
import django

# Configurar Django antes de importar modelos
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kenturcore.settings')
django.setup()

import random
from datetime import datetime, timedelta, date
from decimal import Decimal
from django.utils import timezone
from kenturapp.models import (
    CustomUser, Curso, Actividad, MaterialDidactico, Inscripcion,
    EntregaActividad, Notificacion, Mensaje, Investigacion, Herramienta,
    Alianza, CreditoEducativo, Cuota, ComprobantePago
)

print("Iniciando poblacion de base de datos KENTUR...")

# USUARIOS
print("\nCreando usuarios...")

# Admin
admin, created = CustomUser.objects.get_or_create(
    email='admin@kentur.com',
    defaults={
        'nombres': 'Admin',
        'apellidos': 'Kentur',
        'rol': 'admin',
        'is_staff': True,
        'is_superuser': True,
        'is_active': True
    }
)
if created:
    admin.set_password('admin123')
    admin.save()
    print("Admin creado: admin@kentur.com / admin123")

# Docentes
docentes_data = [
    ('carlos.rodriguez@kentur.com', 'Carlos', 'Rodriguez'),
    ('maria.garcia@kentur.com', 'Maria', 'Garcia'),
    ('juan.martinez@kentur.com', 'Juan', 'Martinez'),
    ('ana.lopez@kentur.com', 'Ana', 'Lopez'),
    ('pedro.sanchez@kentur.com', 'Pedro', 'Sanchez'),
]

docentes = []
for email, nombres, apellidos in docentes_data:
    docente, created = CustomUser.objects.get_or_create(
        email=email,
        defaults={
            'nombres': nombres,
            'apellidos': apellidos,
            'rol': 'docente',
            'is_active': True
        }
    )
    if created:
        docente.set_password('docente123')
        docente.save()
    docentes.append(docente)

print(f"{len(docentes)} docentes creados (password: docente123)")

# Estudiantes
estudiantes_data = [
    ('laura.fernandez@estudiante.com', 'Laura', 'Fernandez'),
    ('diego.ramirez@estudiante.com', 'Diego', 'Ramirez'),
    ('sofia.torres@estudiante.com', 'Sofia', 'Torres'),
    ('andres.castro@estudiante.com', 'Andres', 'Castro'),
    ('valentina.morales@estudiante.com', 'Valentina', 'Morales'),
    ('santiago.ruiz@estudiante.com', 'Santiago', 'Ruiz'),
    ('camila.diaz@estudiante.com', 'Camila', 'Diaz'),
    ('mateo.herrera@estudiante.com', 'Mateo', 'Herrera'),
    ('isabella.gomez@estudiante.com', 'Isabella', 'Gomez'),
    ('lucas.jimenez@estudiante.com', 'Lucas', 'Jimenez'),
    ('martina.vargas@estudiante.com', 'Martina', 'Vargas'),
    ('sebastian.rojas@estudiante.com', 'Sebastian', 'Rojas'),
    ('emma.mendez@estudiante.com', 'Emma', 'Mendez'),
    ('nicolas.ortiz@estudiante.com', 'Nicolas', 'Ortiz'),
    ('mia.silva@estudiante.com', 'Mia', 'Silva'),
]

estudiantes = []
for email, nombres, apellidos in estudiantes_data:
    estudiante, created = CustomUser.objects.get_or_create(
        email=email,
        defaults={
            'nombres': nombres,
            'apellidos': apellidos,
            'rol': 'estudiante',
            'is_active': True
        }
    )
    if created:
        estudiante.set_password('estudiante123')
        estudiante.save()
    estudiantes.append(estudiante)

print(f"{len(estudiantes)} estudiantes creados (password: estudiante123)")

# CURSOS
print("\nCreando cursos...")

cursos_data = [
    ('Introduccion a la Programacion', 'PROG101', 'Fundamentos de programacion con Python', 'basico', 4, 6),
    ('Estructuras de Datos', 'PROG201', 'Listas, pilas, colas, arboles y grafos', 'intermedio', 4, 6),
    ('Bases de Datos', 'BD101', 'Diseno y gestion de bases de datos relacionales', 'intermedio', 3, 4),
    ('Desarrollo Web', 'WEB301', 'HTML, CSS, JavaScript y frameworks modernos', 'avanzado', 4, 8),
    ('Inteligencia Artificial', 'IA401', 'Machine Learning y Deep Learning', 'avanzado', 5, 8),
    ('Matematicas Discretas', 'MAT101', 'Logica, conjuntos, grafos y combinatoria', 'basico', 3, 4),
    ('Algoritmos Avanzados', 'ALG301', 'Analisis y diseno de algoritmos eficientes', 'avanzado', 4, 6),
    ('Redes de Computadoras', 'RED201', 'Protocolos, arquitecturas y seguridad', 'intermedio', 3, 5),
    ('Ingenieria de Software', 'SW301', 'Metodologias agiles y patrones de diseno', 'avanzado', 4, 6),
    ('Calculo Diferencial', 'CAL101', 'Limites, derivadas e integrales', 'basico', 4, 5),
]

cursos = []
for nombre, codigo, descripcion, nivel, creditos, horas in cursos_data:
    docente = random.choice(docentes)
    curso, created = Curso.objects.get_or_create(
        codigo=codigo,
        defaults={
            'nombre': nombre,
            'descripcion': descripcion,
            'nivel': nivel,
            'creditos': creditos,
            'horas_semanales': horas,
            'docente': docente,
            'activo': True
        }
    )
    cursos.append(curso)

print(f"{len(cursos)} cursos creados")

# INSCRIPCIONES
print("\nCreando inscripciones...")

inscripciones_count = 0
for estudiante in estudiantes:
    num_cursos = random.randint(3, 5)
    cursos_estudiante = random.sample(cursos, num_cursos)
    
    for curso in cursos_estudiante:
        estado = random.choice(['activa', 'activa', 'activa', 'completada'])
        progreso = random.randint(30, 100) if estado == 'activa' else 100
        
        inscripcion, created = Inscripcion.objects.get_or_create(
            estudiante=estudiante,
            curso=curso,
            defaults={
                'estado': estado,
                'fecha_inscripcion': timezone.now() - timedelta(days=random.randint(30, 90)),
                'progreso': progreso,
                'calificacion_final': round(random.uniform(3.0, 5.0), 1) if estado == 'completada' else None
            }
        )
        if created:
            inscripciones_count += 1

print(f"{inscripciones_count} inscripciones creadas")

# ACTIVIDADES
print("\nCreando actividades...")

actividades_titulos = [
    'Taller Practico #1', 'Quiz Teorico', 'Proyecto Final',
    'Laboratorio #1', 'Ensayo Academico', 'Presentacion Oral',
    'Examen Parcial', 'Trabajo en Equipo', 'Investigacion',
    'Ejercicios Practicos', 'Caso de Estudio', 'Desarrollo de Aplicacion'
]

actividades = []
for curso in cursos:
    num_actividades = random.randint(4, 8)
    
    for i in range(num_actividades):
        titulo = f"{random.choice(actividades_titulos)} - {curso.codigo}"
        fecha_entrega = date.today() + timedelta(days=random.randint(-30, 60))
        
        actividad = Actividad.objects.create(
            curso=curso,
            titulo=titulo,
            descripcion=f"Descripcion detallada de la actividad {titulo}. Los estudiantes deben completar los objetivos planteados.",
            fecha_entrega=fecha_entrega,
            hora_entrega='23:59:00',
            puntaje_maximo=5.0,
            permite_entrega_tardia=random.choice([True, False]),
            penalizacion_tardia=random.choice([0.0, 0.5, 1.0]),
            activa=True
        )
        actividades.append(actividad)

print(f"{len(actividades)} actividades creadas")

# ENTREGAS
print("\nCreando entregas de actividades...")

entregas_count = 0
for actividad in actividades:
    estudiantes_curso = Inscripcion.objects.filter(
        curso=actividad.curso,
        estado__in=['activa', 'completada']
    ).values_list('estudiante', flat=True)
    
    num_entregas = int(len(estudiantes_curso) * random.uniform(0.6, 0.9))
    estudiantes_entregan = random.sample(list(estudiantes_curso), min(num_entregas, len(estudiantes_curso)))
    
    for estudiante_id in estudiantes_entregan:
        estudiante = CustomUser.objects.get(id=estudiante_id)
        
        dias_diferencia = random.randint(-5, 5)
        fecha_entrega_real = timezone.now() - timedelta(days=abs(dias_diferencia))
        es_tardia = dias_diferencia > 0 and actividad.fecha_entrega < date.today()
        
        if actividad.fecha_entrega < date.today() - timedelta(days=7):
            estado = 'calificada'
            calificacion = round(random.uniform(2.5, 5.0), 1)
        else:
            estado = random.choice(['entregada', 'entregada', 'calificada'])
            calificacion = round(random.uniform(3.0, 5.0), 1) if estado == 'calificada' else None
        
        EntregaActividad.objects.create(
            actividad=actividad,
            estudiante=estudiante,
            archivo_entregado='entregas/ejemplo.pdf',
            fecha_entrega=fecha_entrega_real,
            calificacion=calificacion,
            comentarios=f"Buen trabajo, {estudiante.nombres}. Sigue asi." if calificacion and calificacion >= 4.0 else "Debes mejorar en algunos aspectos.",
            estado=estado,
            fecha_limite_superada=es_tardia
        )
        entregas_count += 1

print(f"{entregas_count} entregas creadas")

# RESUMEN FINAL
print("\n" + "="*50)
print("POBLACION DE BASE DE DATOS COMPLETADA!")
print("="*50)
print(f"""
RESUMEN:
   Usuarios: {CustomUser.objects.count()}
     - Admins: {CustomUser.objects.filter(rol='admin').count()}
     - Docentes: {CustomUser.objects.filter(rol='docente').count()}
     - Estudiantes: {CustomUser.objects.filter(rol='estudiante').count()}
   
   Cursos: {Curso.objects.count()}
   Inscripciones: {Inscripcion.objects.count()}
   Actividades: {Actividad.objects.count()}
   Entregas: {EntregaActividad.objects.count()}

CREDENCIALES:
   Admin: admin@kentur.com / admin123
   Docentes: [email]@kentur.com / docente123
   Estudiantes: [email]@estudiante.com / estudiante123

Base de datos lista para pruebas!
""")
