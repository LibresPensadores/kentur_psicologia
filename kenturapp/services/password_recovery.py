import smtplib
import requests
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.template import TemplateDoesNotExist

logger = logging.getLogger(__name__)

class MailerooService:
    """Servicio para envío de emails usando Maileroo"""
    
    def __init__(self):
        self.smtp_host = getattr(settings, 'EMAIL_HOST', 'smtp.gmail.com')
        self.smtp_port = getattr(settings, 'EMAIL_PORT', 587)
        self.smtp_username = getattr(settings, 'EMAIL_HOST_USER', '')
        self.smtp_password = getattr(settings, 'EMAIL_HOST_PASSWORD', '')
        self.api_key = getattr(settings, 'MAILEROO_API_KEY', '')
        self.api_url = getattr(settings, 'MAILEROO_API_URL', '')
        self.default_from = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@kentur.com')
    
    def send_password_reset_email_smtp(self, user, reset_url):
        """Envía email de recuperación usando SMTP"""
        try:
            # Renderizar template HTML
            try:
                html_content = render_to_string('emails/password_reset.html', {
                    'user': user,
                    'reset_url': reset_url,
                    'site_url': getattr(settings, 'SITE_URL', 'http://localhost:8000'),
                })
            except TemplateDoesNotExist:
                # Fallback: usar template básico
                html_content = self.get_basic_reset_template(user, reset_url)
            
            # Crear versión de texto plano
            text_content = self.create_text_version(user, reset_url)
            
            # Crear mensaje
            message = MIMEMultipart('alternative')
            message['From'] = self.default_from
            message['To'] = user.email
            message['Subject'] = 'Recuperación de Contraseña - Kentur'
            
            # Agregar partes del mensaje
            text_part = MIMEText(text_content, 'plain', 'utf-8')
            html_part = MIMEText(html_content, 'html', 'utf-8')
            
            message.attach(text_part)
            message.attach(html_part)
            
            # Enviar email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.sendmail(self.default_from, [user.email], message.as_string())
            
            logger.info(f"Email de recuperación enviado exitosamente a {user.email}")
            return True
            
        except Exception as e:
            logger.error(f"Error enviando email SMTP a {user.email}: {str(e)}")
            return False
    
    def send_password_reset_email_api(self, user, reset_url):
        """Envía email de recuperación usando API de Maileroo"""
        try:
            # Renderizar template HTML
            try:
                html_content = render_to_string('emails/password_reset.html', {
                    'user': user,
                    'reset_url': reset_url,
                    'site_url': getattr(settings, 'SITE_URL', 'http://localhost:8000'),
                })
            except TemplateDoesNotExist:
                html_content = self.get_basic_reset_template(user, reset_url)
            
            # Crear versión de texto plano
            text_content = self.create_text_version(user, reset_url)
            
            # Payload para API
            payload = {
                'from': self.default_from,
                'to': user.email,
                'subject': 'Recuperación de Contraseña - Kentur',
                'html': html_content,
                'plain': text_content,
            }
            
            # Headers
            headers = {
                'X-API-Key': self.api_key,
                'Content-Type': 'application/x-www-form-urlencoded'
            }
            
            # Realizar petición
            response = requests.post(self.api_url, headers=headers, data=payload, timeout=30)
            
            if response.status_code == 200 and response.json().get('success'):
                logger.info(f"Email de recuperación enviado exitosamente a {user.email} vía API")
                return True
            else:
                error_message = response.json().get('message', 'Error desconocido')
                logger.error(f"Error API Maileroo: {error_message}")
                return False
                
        except Exception as e:
            logger.error(f"Error enviando email API a {user.email}: {str(e)}")
            return False
    
    def send_password_reset_email(self, user, reset_url, method='smtp'):
        """Método principal para enviar email de recuperación"""
        if method == 'api' and self.api_key:
            return self.send_password_reset_email_api(user, reset_url)
        else:
            return self.send_password_reset_email_smtp(user, reset_url)
    
    def send_password_changed_notification(self, user):
        """Envía notificación de cambio de contraseña"""
        try:
            try:
                html_content = render_to_string('emails/password_changed.html', {
                    'user': user,
                    'site_url': getattr(settings, 'SITE_URL', 'http://localhost:8000'),
                })
            except TemplateDoesNotExist:
                html_content = self.get_basic_changed_template(user)
            
            text_content = self.create_changed_text_version(user)
            
            # Usar SMTP para notificaciones
            message = MIMEMultipart('alternative')
            message['From'] = self.default_from
            message['To'] = user.email
            message['Subject'] = 'Contraseña Cambiada - Kentur'
            
            text_part = MIMEText(text_content, 'plain', 'utf-8')
            html_part = MIMEText(html_content, 'html', 'utf-8')
            
            message.attach(text_part)
            message.attach(html_part)
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.sendmail(self.default_from, [user.email], message.as_string())
            
            logger.info(f"Notificación de cambio de contraseña enviada a {user.email}")
            return True
            
        except Exception as e:
            logger.error(f"Error enviando notificación a {user.email}: {str(e)}")
            return False
    
    def get_basic_reset_template(self, user, reset_url):
        """Template básico HTML para recuperación de contraseña"""
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Recuperación de Contraseña - Kentur</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #10B981;">Recuperación de Contraseña - Kentur</h2>
                <p>Hola {user.nombres} {user.apellidos},</p>
                <p>Recibimos una solicitud para restablecer la contraseña de tu cuenta.</p>
                <p>Haz clic en el siguiente enlace para crear una nueva contraseña:</p>
                <p><a href="{reset_url}" style="background: #10B981; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Restablecer Contraseña</a></p>
                <p>Si el botón no funciona, copia y pega este enlace: {reset_url}</p>
                <p><strong>Este enlace expira en 1 hora.</strong></p>
                <p>Si no solicitaste este cambio, ignora este email.</p>
                <hr>
                <p><small>© Kentur - Plataforma Educativa</small></p>
            </div>
        </body>
        </html>
        """
    
    def get_basic_changed_template(self, user):
        """Template básico HTML para notificación de cambio"""
        site_url = getattr(settings, 'SITE_URL', 'http://localhost:8000')
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Contraseña Cambiada - Kentur</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #10B981;">✅ Contraseña Cambiada Exitosamente</h2>
                <p>Hola {user.nombres},</p>
                <p>Te confirmamos que tu contraseña ha sido cambiada exitosamente.</p>
                <p>Tu cuenta está ahora protegida con la nueva contraseña.</p>
                <p><a href="{site_url}/login/" style="background: #10B981; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Iniciar Sesión</a></p>
                <p><strong>Si no fuiste tú quien cambió la contraseña, contacta inmediatamente a soporte.</strong></p>
                <hr>
                <p><small>© Kentur - Plataforma Educativa</small></p>
            </div>
        </body>
        </html>
        """
    
    def create_text_version(self, user, reset_url):
        """Versión de texto plano para recuperación"""
        return f"""
        RECUPERACIÓN DE CONTRASEÑA - KENTUR
        
        Hola {user.nombres} {user.apellidos},
        
        Recibimos una solicitud para restablecer la contraseña de tu cuenta en Kentur.
        
        Para crear una nueva contraseña, visita el siguiente enlace:
        {reset_url}
        
        IMPORTANTE:
        - Este enlace expira en 1 hora
        - Solo funciona una vez
        - Si no solicitaste este cambio, ignora este email
        
        © Kentur - Plataforma Educativa
        """
    
    def create_changed_text_version(self, user):
        """Versión de texto plano para notificación de cambio"""
        site_url = getattr(settings, 'SITE_URL', 'http://localhost:8000')
        return f"""
        CONTRASEÑA CAMBIADA - KENTUR
        
        Hola {user.nombres},
        
        Te confirmamos que tu contraseña ha sido cambiada exitosamente.
        Tu cuenta está ahora protegida con la nueva contraseña.
        
        Puedes iniciar sesión en: {site_url}/login/
        
        Si no fuiste tú quien cambió la contraseña, contacta inmediatamente a soporte.
        
        © Kentur - Plataforma Educativa
        """

# Instancia global del servicio
maileroo_service = MailerooService()