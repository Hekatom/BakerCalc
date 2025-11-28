from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from .models import (
    EfficiencyUnit, TransportConfig, TransportCost, 
    FixedCostType, FixedCost, RecipeFixedCostAllocation,
    VariableCostItem, ProductionVariableCost
)
from recipes.models import Recipe, RecipeProductionLog
from datetime import datetime, date
from decimal import Decimal

# ========== CONFIGURACIÓN DE TRANSPORTE ==========

@login_required
def transport_config_list(request):
    """Lista todas las configuraciones de transporte del usuario"""
    configs = TransportConfig.objects.filter(
        user=request.user
    ).select_related('efficiency_unit').order_by('-is_active', 'vehicle_name')
    
    context = {
        'configs': configs,
    }
    return render(request, 'costs/transport_config_list.html', context)


@login_required
def transport_config_create(request):
    """Crea una nueva configuración de transporte"""
    if request.method == 'POST':
        vehicle_name = request.POST.get('vehicle_name')
        fuel_efficiency = request.POST.get('fuel_efficiency')
        efficiency_unit_id = request.POST.get('efficiency_unit')
        fuel_price_per_liter = request.POST.get('fuel_price_per_liter')
        is_active = request.POST.get('is_active') == 'on'
        
        if vehicle_name and fuel_efficiency and efficiency_unit_id and fuel_price_per_liter:
            try:
                config = TransportConfig.objects.create(
                    user=request.user,
                    vehicle_name=vehicle_name,
                    fuel_efficiency=Decimal(fuel_efficiency),
                    efficiency_unit_id=efficiency_unit_id,
                    fuel_price_per_liter=Decimal(fuel_price_per_liter),
                    is_active=is_active
                )
                messages.success(request, f'Configuración "{config.vehicle_name}" creada exitosamente.')
                return redirect('costs:transport_config_list')
            except (ValueError, TypeError) as e:
                messages.error(request, f'Error en los datos numéricos: {str(e)}')
            except Exception as e:
                messages.error(request, f'Error al crear la configuración: {str(e)}')
        else:
            messages.error(request, 'Por favor completa todos los campos requeridos.')
    
    efficiency_units = EfficiencyUnit.objects.filter(is_active=True)
    context = {
        'efficiency_units': efficiency_units,
    }
    return render(request, 'costs/transport_config_form.html', context)


@login_required
def transport_config_edit(request, pk):
    """Edita una configuración de transporte"""
    config = get_object_or_404(TransportConfig, pk=pk, user=request.user)
    
    if request.method == 'POST':
        vehicle_name = request.POST.get('vehicle_name')
        fuel_efficiency = request.POST.get('fuel_efficiency')
        efficiency_unit_id = request.POST.get('efficiency_unit')
        fuel_price_per_liter = request.POST.get('fuel_price_per_liter')
        is_active = request.POST.get('is_active') == 'on'
        
        if vehicle_name and fuel_efficiency and efficiency_unit_id and fuel_price_per_liter:
            try:
                config.vehicle_name = vehicle_name
                config.fuel_efficiency = Decimal(fuel_efficiency)
                config.efficiency_unit_id = efficiency_unit_id
                config.fuel_price_per_liter = Decimal(fuel_price_per_liter)
                config.is_active = is_active
                config.save()
                
                messages.success(request, f'Configuración "{config.vehicle_name}" actualizada exitosamente.')
                return redirect('costs:transport_config_list')
            except (ValueError, TypeError) as e:
                messages.error(request, f'Error en los datos numéricos: {str(e)}')
            except Exception as e:
                messages.error(request, f'Error al actualizar la configuración: {str(e)}')
        else:
            messages.error(request, 'Por favor completa todos los campos requeridos.')
    
    efficiency_units = EfficiencyUnit.objects.filter(is_active=True)
    context = {
        'config': config,
        'efficiency_units': efficiency_units,
    }
    return render(request, 'costs/transport_config_form.html', context)


@login_required
def transport_config_delete(request, pk):
    """Elimina una configuración de transporte"""
    config = get_object_or_404(TransportConfig, pk=pk, user=request.user)
    
    if request.method == 'POST':
        name = config.vehicle_name
        config.delete()
        messages.success(request, f'Configuración "{name}" eliminada exitosamente.')
    
    return redirect('costs:transport_config_list')


# ========== COSTOS DE TRANSPORTE ==========

@login_required
def transport_cost_create(request):
    """Crea un costo de transporte"""
    if request.method == 'POST':
        recipe_id = request.POST.get('recipe')
        transport_config_id = request.POST.get('transport_config')
        distance_km = request.POST.get('distance_km')
        trip_date = request.POST.get('trip_date')
        notes = request.POST.get('notes', '')
        
        if recipe_id and transport_config_id and distance_km and trip_date:
            # Verificar que la receta y la config pertenezcan al usuario
            recipe = get_object_or_404(Recipe, pk=recipe_id, user=request.user)
            transport_config = get_object_or_404(
                TransportConfig,
                pk=transport_config_id,
                user=request.user
            )
            
            transport_cost = TransportCost.objects.create(
                recipe_id=recipe_id,
                transport_config_id=transport_config_id,
                distance_km=distance_km,
                trip_date=trip_date,
                notes=notes
            )
            messages.success(request, f'Costo de transporte registrado: ${transport_cost.calculated_cost}')
            return redirect('costs:transport_config_list')
        else:
            messages.error(request, 'Por favor completa todos los campos requeridos.')
    
    # Solo mostrar recetas y configs del usuario
    recipes = Recipe.objects.filter(user=request.user)
    configs = TransportConfig.objects.filter(
        user=request.user,
        is_active=True
    ).select_related('efficiency_unit')
    
    context = {
        'recipes': recipes,
        'configs': configs,
        'today': datetime.now().strftime('%Y-%m-%d'),
    }
    return render(request, 'costs/transport_cost_form.html', context)


# ========== TIPOS DE COSTOS FIJOS ==========

@login_required
def fixed_cost_type_list(request):
    """Lista todos los tipos de costos fijos del usuario"""
    cost_types = FixedCostType.objects.filter(user=request.user)
    
    context = {
        'cost_types': cost_types,
    }
    return render(request, 'costs/fixed_cost_type_list.html', context)


@login_required
def fixed_cost_type_create(request):
    """Crea un nuevo tipo de costo fijo"""
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        
        if name:
            cost_type = FixedCostType.objects.create(
                user=request.user,
                name=name,
                description=description
            )
            messages.success(request, f'Tipo de costo "{cost_type.name}" creado exitosamente.')
            return redirect('costs:fixed_cost_type_list')
        else:
            messages.error(request, 'Por favor completa el nombre.')
    
    return render(request, 'costs/fixed_cost_type_form.html')


@login_required
def fixed_cost_type_edit(request, pk):
    """Edita un tipo de costo fijo"""
    cost_type = get_object_or_404(FixedCostType, pk=pk, user=request.user)
    
    if request.method == 'POST':
        cost_type.name = request.POST.get('name')
        cost_type.description = request.POST.get('description', '')
        cost_type.save()
        
        messages.success(request, f'Tipo de costo "{cost_type.name}" actualizado exitosamente.')
        return redirect('costs:fixed_cost_type_list')
    
    context = {
        'cost_type': cost_type,
    }
    return render(request, 'costs/fixed_cost_type_form.html', context)


@login_required
def fixed_cost_type_delete(request, pk):
    """Elimina un tipo de costo fijo"""
    cost_type = get_object_or_404(FixedCostType, pk=pk, user=request.user)
    
    if request.method == 'POST':
        name = cost_type.name
        cost_type.delete()
        messages.success(request, f'Tipo de costo "{name}" eliminado exitosamente.')
    
    return redirect('costs:fixed_cost_type_list')


# ========== COSTOS FIJOS ==========

@login_required
def fixed_cost_list(request):
    """Lista todos los costos fijos del usuario"""
    costs = FixedCost.objects.filter(
        user=request.user
    ).select_related('fixed_cost_type').order_by('-month')
    
    # Filtro por mes
    selected_month = request.GET.get('month')
    if selected_month:
        selected_date = datetime.strptime(selected_month, '%Y-%m')
        costs = costs.filter(month__year=selected_date.year, month__month=selected_date.month)
    
    context = {
        'costs': costs,
        'selected_month': selected_month,
    }
    return render(request, 'costs/fixed_cost_list.html', context)


@login_required
def fixed_cost_create(request):
    """Crea un nuevo costo fijo"""
    if request.method == 'POST':
        fixed_cost_type_id = request.POST.get('fixed_cost_type')
        amount = request.POST.get('amount')
        month = request.POST.get('month')
        payment_date = request.POST.get('payment_date')
        notes = request.POST.get('notes', '')
        
        if fixed_cost_type_id and amount and month and payment_date:
            # Verificar que el tipo de costo pertenezca al usuario
            fixed_cost_type = get_object_or_404(
                FixedCostType,
                pk=fixed_cost_type_id,
                user=request.user
            )
            
            # Convertir month string a date object
            month_date = datetime.strptime(month, '%Y-%m-%d').date()
            
            fixed_cost = FixedCost.objects.create(
                user=request.user,
                fixed_cost_type=fixed_cost_type,
                amount=amount,
                month=month_date,
                payment_date=payment_date,
                notes=notes
            )
            messages.success(request, 'Costo fijo registrado exitosamente.')
            return redirect('costs:fixed_cost_list')
        else:
            messages.error(request, 'Por favor completa todos los campos requeridos.')
    
    # Solo mostrar tipos de costo del usuario
    cost_types = FixedCostType.objects.filter(user=request.user)
    today = datetime.now()
    first_day = today.replace(day=1)
    
    context = {
        'cost_types': cost_types,
        'today': datetime.now().strftime('%Y-%m-%d'),
        'first_day': first_day.strftime('%Y-%m-%d'),
    }
    return render(request, 'costs/fixed_cost_form.html', context)


@login_required
def fixed_cost_edit(request, pk):
    """Edita un costo fijo"""
    fixed_cost = get_object_or_404(FixedCost, pk=pk, user=request.user)
    
    if request.method == 'POST':
        fixed_cost_type_id = request.POST.get('fixed_cost_type')
        
        # Verificar que el tipo de costo pertenezca al usuario
        fixed_cost_type = get_object_or_404(
            FixedCostType,
            pk=fixed_cost_type_id,
            user=request.user
        )
        
        # Convertir month string a date object
        month_date = datetime.strptime(request.POST.get('month'), '%Y-%m-%d').date()
        
        fixed_cost.fixed_cost_type = fixed_cost_type
        fixed_cost.amount = request.POST.get('amount')
        fixed_cost.month = month_date
        fixed_cost.payment_date = request.POST.get('payment_date')
        fixed_cost.notes = request.POST.get('notes', '')
        fixed_cost.save()
        
        messages.success(request, 'Costo fijo actualizado exitosamente.')
        return redirect('costs:fixed_cost_list')
    
    # Solo mostrar tipos de costo del usuario
    cost_types = FixedCostType.objects.filter(user=request.user)
    
    # Calcular el primer día del mes actual
    today = date.today()
    first_day = today.replace(day=1)
    
    context = {
        'fixed_cost': fixed_cost,
        'cost_types': cost_types,
        "first_day": first_day.strftime("%Y-%m-%d"),
        "today": today.strftime("%Y-%m-%d"),
    }
    return render(request, 'costs/fixed_cost_form.html', context)


@login_required
def fixed_cost_delete(request, pk):
    """Elimina un costo fijo"""
    fixed_cost = get_object_or_404(FixedCost, pk=pk, user=request.user)
    
    if request.method == 'POST':
        fixed_cost.delete()
        messages.success(request, 'Costo fijo eliminado exitosamente.')
    
    return redirect('costs:fixed_cost_list')


@login_required
def variable_cost_item_list(request):
    """Lista todos los items de costos variables del usuario"""
    items = VariableCostItem.objects.filter(
        user=request.user
    ).order_by('-is_active', 'name')
    
    context = {
        'items': items,
    }
    return render(request, 'costs/variable_cost_item_list.html', context)


@login_required
def variable_cost_item_create(request):
    """Crea un nuevo item de costo variable"""
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        unit_price = request.POST.get('unit_price')
        unit_name = request.POST.get('unit_name', 'pieza')
        is_active = request.POST.get('is_active') == 'on'
        
        if name and unit_price:
            try:
                item = VariableCostItem.objects.create(
                    user=request.user,
                    name=name,
                    description=description,
                    unit_price=Decimal(unit_price),
                    unit_name=unit_name,
                    is_active=is_active
                )
                messages.success(request, f'Item "{item.name}" creado exitosamente.')
                return redirect('costs:variable_cost_item_list')
            except (ValueError, TypeError) as e:
                messages.error(request, f'Error en los datos: {str(e)}')
        else:
            messages.error(request, 'Por favor completa todos los campos requeridos.')
    
    return render(request, 'costs/variable_cost_item_form.html')


@login_required
def variable_cost_item_edit(request, pk):
    """Edita un item de costo variable"""
    item = get_object_or_404(VariableCostItem, pk=pk, user=request.user)
    
    if request.method == 'POST':
        item.name = request.POST.get('name')
        item.description = request.POST.get('description', '')
        item.unit_price = request.POST.get('unit_price')
        item.unit_name = request.POST.get('unit_name', 'pieza')
        item.is_active = request.POST.get('is_active') == 'on'
        
        try:
            item.save()
            messages.success(request, f'Item "{item.name}" actualizado exitosamente.')
            return redirect('costs:variable_cost_item_list')
        except Exception as e:
            messages.error(request, f'Error al actualizar: {str(e)}')
    
    context = {
        'item': item,
    }
    return render(request, 'costs/variable_cost_item_form.html', context)


@login_required
def variable_cost_item_delete(request, pk):
    """Elimina un item de costo variable"""
    item = get_object_or_404(VariableCostItem, pk=pk, user=request.user)
    
    if request.method == 'POST':
        name = item.name
        item.delete()
        messages.success(request, f'Item "{name}" eliminado exitosamente.')
    
    return redirect('costs:variable_cost_item_list')