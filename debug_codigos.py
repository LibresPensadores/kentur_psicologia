#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kenturcore.settings')
django.setup()

from kenturapp.models import CodigoInscripcion, Curso

# Verificar curso 6
print("\n" + "="*60)
print("DEBUGGING CÓDIGOS DE INSCRIPCIÓN")
print("="*60)

try:
    curso = Curso.objects.get(id=6)
    print(f"\n✓ Curso encontrado: {curso.nombre} (ID: {curso.id})")
except Curso.DoesNotExist:
    print("\n✗ ERROR: Curso con ID 6 no existe")
    exit()

# Ver todos los códigos del curso
print(f"\n--- Códigos en el curso {curso.nombre} ---")
codigos = CodigoInscripcion.objects.filter(curso=curso)
print(f"Total de códigos: {codigos.count()}")

if codigos.count() == 0:
    print("⚠️  No hay códigos generados para este curso")
else:
    # Agrupar por estado
    for estado in ['activo', 'usado', 'vencido', 'cancelado']:
        codigos_estado = codigos.filter(estado=estado)
        print(f"\n{estado.upper()}: {codigos_estado.count()}")
        if codigos_estado.exists():
            for cod in codigos_estado[:5]:  # Mostrar primeros 5
                print(f"  - {cod.codigo} (Vencimiento: {cod.fecha_vencimiento})")
            if codigos_estado.count() > 5:
                print(f"  ... y {codigos_estado.count() - 5} más")

# Buscar el código específico
print(f"\n--- Búsqueda del código D28MDQEIULPA ---")
codigo_especifico = CodigoInscripcion.objects.filter(codigo='D28MDQEIULPA').first()

if codigo_especifico:
    print(f"✓ Código encontrado")
    print(f"  - Curso: {codigo_especifico.curso.nombre} (ID: {codigo_especifico.curso.id})")
    print(f"  - Estado: {codigo_especifico.estado}")
    print(f"  - Vencimiento: {codigo_especifico.fecha_vencimiento}")
    print(f"  - Generado por: {codigo_especifico.generado_por.email if codigo_especifico.generado_por else 'N/A'}")
else:
    print("✗ Código NO encontrado en la BD")

print("\n" + "="*60 + "\n")
