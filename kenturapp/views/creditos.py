from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from kenturapp.decorators import role_required
from kenturapp.models import CreditoEducativo, Cuota
from django.contrib import messages
from decimal import Decimal
from django.utils import timezone

# ===== SIMULADOR DE CREDITO =====

@login_required
@role_required('estudiante', 'cliente')
def simulador_credito(request):
    """
    Simulador de creditos educativos
    """
    resultado = None
    
    if request.method == 'POST':
        try:
            monto = Decimal(request.POST.get('monto', 0))
            plazo_meses = int(request.POST.get('plazo_meses', 12))
            tasa_interes_anual = Decimal(request.POST.get('tasa_interes', 12))
            
            if monto <= 0 or plazo_meses <= 0:
                messages.error(request, 'Los valores deben ser mayores a cero')
                return redirect('simulador_credito')
            
            # Calcular interes mensual
            tasa_interes_mensual = tasa_interes_anual / 12 / 100
            
            # Calcular cuota mensual
            if tasa_interes_mensual > 0:
                cuota_mensual = monto * (
                    tasa_interes_mensual * (1 + tasa_interes_mensual) ** plazo_meses
                ) / (
                    (1 + tasa_interes_mensual) ** plazo_meses - 1
                )
            else:
                cuota_mensual = monto / plazo_meses
            
            total_a_pagar = cuota_mensual * plazo_meses
            total_intereses = total_a_pagar - monto
            
            resultado = {
                'monto_solicitado': monto,
                'plazo_meses': plazo_meses,
                'tasa_interes_anual': tasa_interes_anual,
                'tasa_interes_mensual': tasa_interes_mensual * 100,
                'cuota_mensual': round(cuota_mensual, 2),
                'total_a_pagar': round(total_a_pagar, 2),
                'total_intereses': round(total_intereses, 2),
            }
            
            messages.success(request, 'Simulacion realizada exitosamente')
            
        except (ValueError, TypeError) as e:
            messages.error(request, f'Error en los datos ingresados: {str(e)}')
            return redirect('simulador_credito')
    
    context = {
        'resultado': resultado,
    }
    
    return render(request, 'creditos/simulador.html', context)


# ===== SOLICITAR CREDITO =====

@login_required
@role_required('estudiante', 'cliente')
def solicitar_credito(request):
    """Formulario para solicitar un credito educativo"""
    if request.method == 'POST':
        try:
            monto = Decimal(request.POST.get('monto', 0))
            plazo_meses = int(request.POST.get('plazo_meses', 12))
            capacidad_pago = Decimal(request.POST.get('capacidad_pago', 0))
            proposito = request.POST.get('proposito', '')
            descripcion = request.POST.get('descripcion', '')
            
            # Crear solicitud (ajustar segun campos de tu modelo)
            credito = CreditoEducativo.objects.create(
                usuario=request.user,
                monto_solicitado=monto,
                capacidad_pago=capacidad_pago,
                tasa_interes=12.0,
                estado='solicitado',
            )
            
            messages.success(
                request, 
                'Solicitud enviada! Te contactaremos en las proximas 48 horas.'
            )
            
            if request.user.rol == 'estudiante':
                return redirect('dashboard_estudiante')
            else:
                return redirect('dashboard_cliente_credito')
            
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
            return redirect('solicitar_credito')
    
    return render(request, 'creditos/solicitar.html')


# ===== LISTA DE CREDITOS =====

@login_required
@role_required('estudiante', 'cliente')
def lista_creditos(request):
    """Lista de creditos del usuario"""
    creditos = CreditoEducativo.objects.filter(
        usuario=request.user
    ).order_by('-fecha_solicitud')
    
    context = {
        'creditos': creditos,
    }
    
    return render(request, 'creditos/lista.html', context)


# ===== ESTADO DE CUENTA =====

@login_required
@role_required('estudiante', 'cliente')
def estado_cuenta(request):
    """Estado de cuenta de creditos aprobados"""
    creditos_aprobados = CreditoEducativo.objects.filter(
        usuario=request.user,
        estado='aprobado'
    )
    
    total_prestado = sum(c.monto_solicitado for c in creditos_aprobados)
    total_pagado = 0
    
    for credito in creditos_aprobados:
        cuotas_pagadas = Cuota.objects.filter(
            credito=credito,
            pagada=True
        )
        total_pagado += sum(c.valor for c in cuotas_pagadas)
    
    saldo_pendiente = total_prestado - total_pagado
    
    context = {
        'creditos': creditos_aprobados,
        'total_prestado': total_prestado,
        'total_pagado': total_pagado,
        'saldo_pendiente': saldo_pendiente,
    }
    
    return render(request, 'creditos/estado_cuenta.html', context)