import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kenturcore.settings')
django.setup()

from kenturapp.models import Inscripcion, CustomUser

print("\n" + "="*60)
print("DEBUG INSCRIPCIONES")
print("="*60)

# Obtener el usuario actual
try:
    usuario = CustomUser.objects.filter(rol='estudiante').first()
    if usuario:
        print(f"\n✓ Usuario encontrado: {usuario.email} ({usuario.get_full_name()})")
        
        # Ver todas las inscripciones de este usuario
        inscripciones = Inscripcion.objects.filter(estudiante=usuario).select_related('curso')
        print(f"\nTotal de inscripciones: {inscripciones.count()}")
        
        for insc in inscripciones:
            print(f"\n  ID: {insc.id}")
            print(f"  Curso: {insc.curso.nombre} (ID: {insc.curso.id})")
            print(f"  Estado: '{insc.estado}' (tipo: {type(insc.estado).__name__})")
            print(f"  Fecha: {insc.fecha_inscripcion}")
    else:
        print("❌ No se encontró usuario estudiante")
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
