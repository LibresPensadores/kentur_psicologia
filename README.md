# 🚀 Proyecto Kentur

¡Bienvenido al **Proyecto Kentur**! Una plataforma educativa integral diseñada para transformar la gestión académica y la experiencia de aprendizaje. Construida con un enfoque robusto en Django, Kentur permite a instituciones, docentes y estudiantes interactuar en un entorno digital moderno y eficiente.

---

## 🌟 Características Principales

### 👨‍🏫 Para Docentes (El Cerebro)

- **Gestión de Cursos:** Creación y administración completa de programas de formación.
- **Banco de Preguntas Avanzado:** Creación de preguntas reutilizables (Selección múltiple, Emparejamiento, F/V, Ensayo).
- **Sistema de Exámenes:** Programación de parciales y quices con control de tiempo, intentos y seguridad.
- **Calificación Dinámica:** Herramientas para calificar entregas con comentarios y feedback instantáneo.
- **Generación de Códigos:** Sistema único de códigos de inscripción para el control de acceso a cursos.

### 🎓 Para Estudiantes (El Corazón)

- **Dashboards Personalizados:** Vista clara de cursos inscritos y progreso actual.
- **Gestión de Actividades:** Seguimiento de tareas pendientes y fechas de entrega.
- **Centro de Recursos:** Acceso a material didáctico (Videos, PDF, Enlaces).
- **Exámenes en Línea:** Interfaz fluida para realizar evaluaciones.

### 🛡️ Administración y Otros Roles

- **Gestión de Usuarios:** Control total sobre roles de Docente, Estudiante, Aliado y Cliente Crédito.
- **Sistema de Notificaciones:** Alertas automáticas para inscripciones y calificaciones.
- **Seguridad:** Basado en el modelo de usuario personalizado de Django.

---

## 🛠️ Stack Tecnológico

- **Backend:** [Django 5.0+](https://www.djangoproject.com/)
- **Base de Datos:** SQLite (Desarrollo) / PostgreSQL (Producción)
- **Frontend:** HTML5, CSS3 (Vanilla + Custom Styles), JavaScript.
- **Manejo de Archivos:** Pillow
- **Integración de Emails:** SMTP con soporte para Maileroo.
- **Configuración:** `django-environ` para variables de entorno.

---

## 🚀 Instalación Local

Sigue estos pasos para poner a correr Kentur en tu máquina:

1.  **Clonar el repositorio:**

    ```bash
    git clone <url-del-repositorio>
    cd PROYECTO-KENTUR
    ```

2.  **Crear y activar entorno virtual:**

    ```bash
    python -m venv venv
    # En Windows:
    .\venv\Scripts\activate
    # En Mac/Linux:
    source venv/bin/activate
    ```

3.  **Instalar dependencias:**

    ```bash
    pip install -r requirements.txt
    ```

4.  **Configurar variables de entorno:**
    Crea un archivo `.env` en la raíz del proyecto basándote en lo siguiente:

    ```env
    DEBUG=True
    SECRET_KEY=tu-clave-secreta-aqui
    DATABASE_URL=sqlite:///db.sqlite3
    SITE_URL=http://127.0.0.1:8000
    ```

5.  **Migraciones y Datos de Prueba:**

    ```bash
    python manage.py migrate
    python populate_db.py  # Módulo incluido para datos iniciales
    ```

6.  **Iniciar Servidor:**
    ```bash
    python manage.py runserver
    ```

---

## 🚂 Despliegue en Railway (Producción)

Este proyecto está listo para ser desplegado en **Railway**. Sigue estos pasos clave:

### 1. Requisitos para Producción

Asegúrate de tener instalados `gunicorn` y `whitenoise` (añadir al `requirements.txt` si no están):

```bash
pip install gunicorn whitenoise
```

### 2. Archivo `Procfile`

Crea un archivo llamado `Procfile` (sin extensión) en la raíz:

```text
web: gunicorn kenturcore.wsgi
```

### 3. Configuralas Variables en Railway

En el dashboard de Railway, añade las siguientes variables:

- `DEBUG`: `False`
- `SECRET_KEY`: Una cadena larga y aleatoria.
- `ALLOWED_HOSTS`: Tu dominio de Railway (ej: `kentur.up.railway.app`).
- `DATABASE_URL`: Se genera automáticamente al añadir una base de datos PostgreSQL en Railway.
- `DISABLE_COLLECTSTATIC`: `0`

### 4. Configuración de Base de Datos

Railway inyectará automáticamente una URL de conexión si añades un servicio de **PostgreSQL** a tu proyecto.

---

## 🗺️ Roadmap (Lo que sigue)

El proyecto está en constante evolución. Esto es lo que falta por implementar:

- [ ] **Notificaciones Push/Real-time:** Integración con Django Channels.
- [ ] **Módulo de Reportes Avanzados:** Gráficas estadísticas de rendimiento por curso.
- [ ] **Pasarela de Pagos:** Integración para el rol de Cliente Crédito.
- [ ] **App Móvil:** Desarrollo de una versión móvil nativa/híbrida.
- [ ] **Tests Automatizados:** Incrementar la cobertura de pruebas unitarias y de integración.

---

## 📝 Nota del Desarrollador

Proyecto desarrollado con ❤️ para mejorar la educación digital. Si encuentras algún bug o tienes una sugerencia, ¡no dudes en abrir un issue!

---

_Desarrollado por [Tu Nombre/Organización]_
