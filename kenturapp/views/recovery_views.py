from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.hashers import make_password
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.cache import never_cache
from django.utils.decorators import method_decorator
from django.views.generic import View
from django.http import JsonResponse
from django.urls import reverse
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password
import logging
import uuid

from kenturapp.models import CustomUser, PasswordResetToken
from kenturapp.services.password_recovery import maileroo_service

logger = logging.getLogger(__name__)

@method_decorator([csrf_protect, never_cache], name='dispatch')
class PasswordResetRequestView(View):
    """Vista para solicitar recuperación de contraseña"""
    
    def get(self, request):
        """Mostrar formulario de solicitud"""
        if request.user.is_authenticated:
            return redirect('home_view')
        return render(request, 'auth/password_reset_request.html')
    
    def post(self, request):
        """Procesar solicitud de recuperación"""
        email = request.POST.get('email', '').strip().lower()
        
        if not email:
            messages.error(request, 'Por favor ingresa tu dirección de email.')
            return render(request, 'auth/password_reset_request.html', {
                'form_data': request.POST
            })
        
        try:
            user = CustomUser.objects.get(email=email, is_active=True)
            
            # Invalidar tokens anteriores del usuario
            PasswordResetToken.objects.filter(
                user=user, 
                used=False, 
                expires_at__gt=timezone.now()
            ).update(used=True)
            
            # Crear nuevo token
            reset_token = PasswordResetToken.objects.create(
                user=user,
                ip_address=self.get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
            )
            
            # Generar URL de recuperación
            reset_url = request.build_absolute_uri(
                reverse('password_reset_confirm', kwargs={'token': reset_token.token})
            )
            
            # Enviar email
            email_sent = maileroo_service.send_password_reset_email(
                user=user,
                reset_url=reset_url,
                method='smtp'
            )
            
            if email_sent:
                messages.success(
                    request, 
                    f'Se ha enviado un enlace de recuperación a {email}. '
                    'Revisa tu email (incluyendo la carpeta de spam).'
                )
                logger.info(f"Token de recuperación creado para {email}")
            else:
                messages.error(
                    request, 
                    'Hubo un problema enviando el email. Inténtalo de nuevo más tarde.'
                )
                
        except CustomUser.DoesNotExist:
            # Por seguridad, no revelamos si el email existe o no
            messages.success(
                request, 
                f'Si existe una cuenta con el email {email}, '
                'recibirás un enlace de recuperación en unos minutos.'
            )
            logger.warning(f"Intento de recuperación para email inexistente: {email}")
        
        except Exception as e:
            logger.error(f"Error en recuperación de contraseña: {str(e)}")
            messages.error(
                request, 
                'Ocurrió un error inesperado. Inténtalo de nuevo más tarde.'
            )
        
        return render(request, 'auth/password_reset_request.html', {
            'email_sent': True,
            'email': email
        })
    
    def get_client_ip(self, request):
        """Obtiene la IP del cliente"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


@method_decorator([csrf_protect, never_cache], name='dispatch')
class PasswordResetConfirmView(View):
    """Vista para confirmar y cambiar contraseña"""
    
    def get(self, request, token):
        """Mostrar formulario de nueva contraseña"""
        if request.user.is_authenticated:
            return redirect('home_view')
        
        reset_token = self.get_valid_token(token)
        if not reset_token:
            messages.error(
                request, 
                'El enlace de recuperación es inválido o ha expirado. '
                'Solicita un nuevo enlace de recuperación.'
            )
            return redirect('password_reset_request')
        
        context = {
            'token': str(token),  # Convertir a string para el template
            'user': reset_token.user,
            'expires_at': reset_token.expires_at,
            'reset_token': reset_token,
        }
        
        return render(request, 'auth/password_reset_confirm.html', context)
    
    def post(self, request, token):
        """Procesar cambio de contraseña"""
        reset_token = self.get_valid_token(token)
        if not reset_token:
            messages.error(
                request, 
                'El enlace de recuperación es inválido o ha expirado.'
            )
            return redirect('password_reset_request')
        
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')
        
        # Validaciones
        errors = []
        
        if not password:
            errors.append('La contraseña es requerida.')
        
        if password != password_confirm:
            errors.append('Las contraseñas no coinciden.')
        
        if len(password) < 6:
            errors.append('La contraseña debe tener mínimo 6 caracteres.')
        
        # Validar fortaleza de contraseña
        try:
            validate_password(password, reset_token.user)
        except ValidationError as e:
            errors.extend(e.messages)
        
        if errors:
            for error in errors:
                messages.error(request, error)
            return self.get(request, token)
        
        try:
            # Cambiar contraseña
            user = reset_token.user
            user.password = make_password(password)
            user.save()
            
            # Marcar token como usado
            reset_token.mark_as_used()
            
            # Enviar notificación de cambio
            maileroo_service.send_password_changed_notification(user)
            
            messages.success(
                request, 
                'Tu contraseña ha sido cambiada exitosamente. Ya puedes iniciar sesión con tu nueva contraseña.'
            )
            
            logger.info(f"Contraseña cambiada exitosamente para {user.email}")
            return redirect('login_view')
            
        except Exception as e:
            logger.error(f"Error cambiando contraseña: {str(e)}")
            messages.error(
                request, 
                'Ocurrió un error cambiando la contraseña. Inténtalo de nuevo.'
            )
            return self.get(request, token)
    
    def get_valid_token(self, token_param):
        """Obtiene y valida un token de recuperación"""
        try:
            # Manejar si token_param es UUID o string
            if isinstance(token_param, uuid.UUID):
                token_uuid = token_param
            else:
                # Si es string, intentar convertir a UUID
                token_uuid = uuid.UUID(str(token_param))
            
            # Buscar el token en la base de datos
            reset_token = PasswordResetToken.objects.get(token=token_uuid)
            
            # Verificar si el token es válido
            if reset_token.is_valid():
                return reset_token
            else:
                logger.warning(f"Token inválido o expirado: {token_uuid}")
                return None
                
        except (ValueError, TypeError) as e:
            logger.error(f"Error de formato en token: {token_param} - {str(e)}")
            return None
        except PasswordResetToken.DoesNotExist:
            logger.warning(f"Token no encontrado: {token_param}")
            return None
        except Exception as e:
            logger.error(f"Error inesperado validando token: {str(e)}")
            return None


class PasswordResetStatusView(View):
    """Vista AJAX para verificar estado del token"""
    
    def get(self, request, token):
        """Verifica si un token es válido"""
        try:
            # Manejar si token es UUID o string
            if isinstance(token, uuid.UUID):
                token_uuid = token
            else:
                token_uuid = uuid.UUID(str(token))
            
            reset_token = PasswordResetToken.objects.get(token=token_uuid)
            
            is_valid = reset_token.is_valid()
            
            return JsonResponse({
                'valid': is_valid,
                'expires_at': reset_token.expires_at.isoformat() if is_valid else None,
                'user_email': reset_token.user.email if is_valid else None,
                'time_remaining': str(reset_token.expires_at - timezone.now()) if is_valid else None,
                'used': reset_token.used,
                'created_at': reset_token.created_at.isoformat()
            })
            
        except (ValueError, TypeError) as e:
            return JsonResponse({
                'valid': False,
                'error': f'Formato de token inválido: {str(e)}'
            })
        except PasswordResetToken.DoesNotExist:
            return JsonResponse({
                'valid': False,
                'error': 'Token no encontrado'
            })
        except Exception as e:
            logger.error(f"Error verificando estado del token: {str(e)}")
            return JsonResponse({
                'valid': False,
                'error': 'Error interno del servidor'
            })