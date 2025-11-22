"""
Script para resetear la base de datos PostgreSQL
"""
import os
import django
from django.conf import settings

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kenturcore.settings')
django.setup()

from django.db import connection

def reset_database():
    """Elimina todas las tablas y recrea el schema"""
    with connection.cursor() as cursor:
        try:
            # Eliminar el schema public y recrearlo
            cursor.execute("DROP SCHEMA public CASCADE;")
            cursor.execute("CREATE SCHEMA public;")
            cursor.execute("GRANT ALL ON SCHEMA public TO postgres;")
            cursor.execute("GRANT ALL ON SCHEMA public TO public;")
            print("✅ Base de datos reseteada exitosamente")
        except Exception as e:
            print(f"❌ Error al resetear la base de datos: {e}")

if __name__ == "__main__":
    reset_database()
