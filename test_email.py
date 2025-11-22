import os
import sys
import django
from pathlib import Path

# Configurar Django
BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kenturcore.settings')
django.setup()

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.utils import timezone
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EmailTester:
    """Clase para probar el envío de emails"""
    
    def __init__(self):
        self.smtp_host = settings.EMAIL_HOST
        self.smtp_port = settings.EMAIL_PORT
        self.smtp_username = settings.EMAIL_HOST_USER
        self.smtp_password = settings.EMAIL_HOST_PASSWORD
        self.default_from = settings.DEFAULT_FROM_EMAIL
        
        print("🔧 Configuración de Email:")
        print(f"   Host: {self.smtp_host}")
        print(f"   Puerto: {self.smtp_port}")
        print(f"   Usuario: {self.smtp_username}")
        print(f"   De: {self.default_from}")
        print(f"   TLS: {settings.EMAIL_USE_TLS}")
        print(f"   SSL: {settings.EMAIL_USE_SSL}")
        print("=" * 50)
    
    def test_connection(self):
        """Prueba la conexión SMTP"""
        try:
            print("🔌 Probando conexión SMTP...")
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                print("✅ Conexión establecida")
                
                server.starttls()
                print("✅ TLS habilitado")
                
                server.login(self.smtp_username, self.smtp_password)
                print("✅ Autenticación exitosa")
                
            return True
            
        except Exception as e:
            print(f"❌ Error de conexión: {str(e)}")
            return False
    
    def send_test_email_simple(self, to_email):
        """Envía un email de prueba simple"""
        try:
            print(f"📧 Enviando email simple a {to_email}...")
            
            # Crear mensaje
            message = MIMEText("¡Hola! Este es un email de prueba desde Kentur. 🎓", 'plain', 'utf-8')
            message['From'] = self.default_from
            message['To'] = to_email
            message['Subject'] = 'Prueba de Email - Kentur'
            
            # Enviar
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.sendmail(self.smtp_username, [to_email], message.as_string())
            
            print("✅ Email simple enviado exitosamente")
            return True
            
        except Exception as e:
            print(f"❌ Error enviando email simple: {str(e)}")
            return False
    
    def send_test_email_html(self, to_email):
        """Envía un email de prueba con HTML"""
        try:
            print(f"📧 Enviando email HTML a {to_email}...")
            
            # Crear contenido HTML
            html_content = """
            <!DOCTYPE html>
            <html lang="es">
            <head>
                <meta charset="UTF-8">
                <style>
                    body { font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; }
                    .header { background: #10B981; color: white; padding: 20px; text-align: center; border-radius: 8px 8px 0 0; }
                    .content { background: white; padding: 20px; border: 1px solid #E5E7EB; }
                    .footer { background: #F3F4F6; padding: 15px; text-align: center; border-radius: 0 0 8px 8px; color: #6B7280; }
                    .btn { background: #10B981; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block; }
                </style>
            </head>
            <body>
                <div class="header">
                    <h1>🎓 Kentur</h1>
                    <h2>Email de Prueba</h2>
                </div>
                <div class="content">
                    <p>¡Hola!</p>
                    <p>Este es un <strong>email de prueba</strong> desde el sistema Kentur.</p>
                    <p>Fecha y hora: <code>{datetime}</code></p>
                    <p>Si recibes este mensaje, significa que:</p>
                    <ul>
                        <li>✅ La configuración SMTP está funcionando</li>
                        <li>✅ Los emails HTML se renderizan correctamente</li>
                        <li>✅ El sistema está listo para enviar emails de recuperación</li>
                    </ul>
                    <p style="text-align: center;">
                        <a href="http://127.0.0.1:8000" class="btn">Visitar Kentur</a>
                    </p>
                </div>
                <div class="footer">
                    <p>Este es un email automático de prueba.</p>
                    <p><strong>Kentur</strong> - Plataforma Educativa</p>
                </div>
            </body>
            </html>
            """.format(datetime=timezone.now().strftime("%d/%m/%Y %H:%M:%S"))
            
            # Crear versión de texto
            text_content = f"""
            KENTUR - Email de Prueba
            
            ¡Hola!
            
            Este es un email de prueba desde el sistema Kentur.
            Fecha y hora: {timezone.now().strftime("%d/%m/%Y %H:%M:%S")}
            
            Si recibes este mensaje, significa que:
            - La configuración SMTP está funcionando
            - El sistema está listo para enviar emails de recuperación
            
            Kentur - Plataforma Educativa
            """
            
            # Crear mensaje multipart
            message = MIMEMultipart('alternative')
            message['From'] = self.default_from
            message['To'] = to_email
            message['Subject'] = 'Prueba HTML - Sistema Kentur 🎓'
            
            # Agregar partes
            text_part = MIMEText(text_content, 'plain', 'utf-8')
            html_part = MIMEText(html_content, 'html', 'utf-8')
            
            message.attach(text_part)
            message.attach(html_part)
            
            # Enviar
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.sendmail(self.smtp_username, [to_email], message.as_string())
            
            print("✅ Email HTML enviado exitosamente")
            return True
            
        except Exception as e:
            print(f"❌ Error enviando email HTML: {str(e)}")
            return False
    
    def send_recovery_test_email(self, to_email):
        """Envía un email simulando recuperación de contraseña"""
        try:
            print(f"📧 Enviando email de recuperación simulado a {to_email}...")
            
            # Crear contenido HTML de recuperación
            html_content = """
            <!DOCTYPE html>
            <html lang="es">
            <head>
                <meta charset="UTF-8">
                <style>
                    body {
                        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                        line-height: 1.6;
                        color: #333;
                        max-width: 600px;
                        margin: 0 auto;
                        padding: 20px;
                        background-color: #f8f9fa;
                    }
                    .container {
                        background: white;
                        border-radius: 12px;
                        padding: 40px;
                        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                    }
                    .header {
                        text-align: center;
                        margin-bottom: 30px;
                        border-bottom: 2px solid #10B981;
                        padding-bottom: 20px;
                    }
                    .logo {
                        font-size: 32px;
                        font-weight: bold;
                        color: #10B981;
                        margin-bottom: 10px;
                    }
                    .btn {
                        display: inline-block;
                        background-color: #10B981;
                        color: white;
                        padding: 15px 30px;
                        text-decoration: none;
                        border-radius: 8px;
                        font-weight: 600;
                        margin: 20px 0;
                    }
                    .info-box {
                        background-color: #EFF6FF;
                        border-left: 4px solid #3B82F6;
                        padding: 15px;
                        margin: 20px 0;
                        border-radius: 4px;
                    }
                    .footer {
                        text-align: center;
                        margin-top: 30px;
                        padding-top: 20px;
                        border-top: 1px solid #E5E7EB;
                        color: #6B7280;
                        font-size: 14px;
                    }
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <div class="logo">🎓 Kentur</div>
                        <h1>Prueba de Recuperacion de Contraseña</h1>
                    </div>
                    <div class="content">
                        <p>¡Hola Luis!</p>
                        <p>Este es un <strong>email de prueba</strong> del sistema de recuperación de contraseña de Kentur.</p>
                        <p>En un caso real, aquí habría un enlace seguro para cambiar tu contraseña:</p>
                        <div style="text-align: center;">
                            <a href="http://127.0.0.1:8000/password-reset/confirm/test-token/" class="btn">
                                Cambiar mi Contraseña (PRUEBA)
                            </a>
                        </div>
                        <div class="info-box">
                            <strong>🔒 Información de prueba:</strong>
                            <ul>
                                <li>Fecha: {datetime}</li>
                                <li>Estado: Funcionando correctamente ✅</li>
                                <li>Configuración SMTP: OK ✅</li>
                                <li>Templates de email: OK ✅</li>
                            </ul>
                        </div>
                        <p><strong>Nota:</strong> Este es solo un email de prueba. El sistema de recuperación está listo para funcionar.</p>
                    </div>
                    <div class="footer">
                        <p><strong>Kentur - Plataforma Educativa</strong></p>
                        <p>Sistema de recuperación de contraseña - Prueba exitosa</p>
                    </div>
                </div>
            </body>
            </html>
            """.format(datetime=timezone.now().strftime("%d/%m/%Y %H:%M:%S"))
            
            # Crear mensaje
            message = MIMEMultipart('alternative')
            message['From'] = self.default_from
            message['To'] = to_email
            message['Subject'] = '🔐 Prueba: Recuperacion de Contraseña - Kentur'
            
            # Agregar contenido
            html_part = MIMEText(html_content, 'html', 'utf-8')
            message.attach(html_part)
            
            # Enviar
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.sendmail(self.smtp_username, [to_email], message.as_string())
            
            print("✅ Email de recuperación simulado enviado exitosamente")
            return True
            
        except Exception as e:
            print(f"❌ Error enviando email de recuperación: {str(e)}")
            return False

def main():
    """Función principal del script de prueba"""
    print("🎓 KENTUR - Script de Prueba de Email")
    print("=" * 50)
    
    # Email de destino
    test_email = "lassoluis03@gmail.com"
    
    # Crear instancia del tester
    tester = EmailTester()
    
    # Probar conexión
    if not tester.test_connection():
        print("❌ No se pudo establecer conexión. Verifica la configuración.")
        return
    
    print("\n" + "=" * 50)
    
    # Menú de opciones
    print("📧 Opciones de prueba:")
    print("1. Email simple")
    print("2. Email HTML completo")
    print("3. Email de recuperación simulado")
    print("4. Todos los anteriores")
    
    try:
        option = input("\nSelecciona una opción (1-4): ").strip()
        
        print("\n" + "=" * 50)
        
        success_count = 0
        total_tests = 0
        
        if option in ['1', '4']:
            total_tests += 1
            if tester.send_test_email_simple(test_email):
                success_count += 1
            print()
        
        if option in ['2', '4']:
            total_tests += 1
            if tester.send_test_email_html(test_email):
                success_count += 1
            print()
        
        if option in ['3', '4']:
            total_tests += 1
            if tester.send_recovery_test_email(test_email):
                success_count += 1
            print()
        
        # Resumen
        print("=" * 50)
        print("📊 RESUMEN DE PRUEBAS:")
        print(f"   Exitosas: {success_count}/{total_tests}")
        print(f"   Email destino: {test_email}")
        
        if success_count == total_tests:
            print("🎉 ¡Todas las pruebas exitosas! El sistema de email está funcionando.")
        else:
            print("⚠️  Algunas pruebas fallaron. Revisa la configuración.")
        
        print("=" * 50)
        
    except KeyboardInterrupt:
        print("\n❌ Prueba cancelada por el usuario.")
    except Exception as e:
        print(f"❌ Error inesperado: {str(e)}")

if __name__ == "__main__":
    main()