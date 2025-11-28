from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Recipe, RecipeIngredient, RecipeProductionLog
from ingredients.models import Ingredient, Unit, UnitType
from datetime import datetime, date
from decimal import Decimal

# ========== RECETAS ==========

@login_required
def recipe_list(request):
    """Lista todas las recetas del usuario"""
    recipes = Recipe.objects.filter(user=request.user)
    
    context = {
        'recipes': recipes,
    }
    return render(request, 'recipes/recipe_list.html', context)


@login_required
def recipe_create(request):
    """Crea una nueva receta"""
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        servings = request.POST.get('servings', 1)
        preparation_time = request.POST.get('preparation_time')
        notes = request.POST.get('notes', '')
        
        if name:
            recipe = Recipe.objects.create(
                user=request.user,
                name=name,
                description=description,
                servings=servings,
                preparation_time=preparation_time if preparation_time else None,
                notes=notes
            )
            messages.success(request, f'Receta "{recipe.name}" creada exitosamente.')
            return redirect('recipes:recipe_detail', pk=recipe.pk)
        else:
            messages.error(request, 'Por favor completa el nombre de la receta.')
    
    return render(request, 'recipes/recipe_form.html')


@login_required
def recipe_edit(request, pk):
    """Edita una receta existente"""
    recipe = get_object_or_404(Recipe, pk=pk, user=request.user)
    
    if request.method == 'POST':
        recipe.name = request.POST.get('name')
        recipe.description = request.POST.get('description', '')
        recipe.servings = request.POST.get('servings', 1)
        preparation_time = request.POST.get('preparation_time')
        recipe.preparation_time = preparation_time if preparation_time else None
        recipe.notes = request.POST.get('notes', '')
        recipe.save()
        
        messages.success(request, f'Receta "{recipe.name}" actualizada exitosamente.')
        return redirect('recipes:recipe_detail', pk=recipe.pk)
    
    context = {
        'recipe': recipe,
    }
    return render(request, 'recipes/recipe_form.html', context)


@login_required
def recipe_detail(request, pk):
    """Muestra el detalle de una receta"""
    recipe = get_object_or_404(Recipe, pk=pk, user=request.user)
    recipe_ingredients = recipe.recipe_ingredients.all().select_related('ingredient', 'unit')
    production_logs = recipe.production_logs.all().order_by('-production_date')[:10]
    
    total_cost = recipe.get_total_ingredient_cost()
    cost_per_serving = recipe.get_cost_per_serving()
    
    context = {
        'recipe': recipe,
        'recipe_ingredients': recipe_ingredients,
        'production_logs': production_logs,
        'total_cost': total_cost,
        'cost_per_serving': cost_per_serving,
    }
    return render(request, 'recipes/recipe_detail.html', context)


@login_required
def recipe_delete(request, pk):
    """Elimina una receta"""
    recipe = get_object_or_404(Recipe, pk=pk, user=request.user)
    
    if request.method == 'POST':
        name = recipe.name
        recipe.delete()
        messages.success(request, f'Receta "{name}" eliminada exitosamente.')
        return redirect('recipes:recipe_list')
    
    return redirect('recipes:recipe_detail', pk=pk)


# ========== INGREDIENTES DE RECETA ==========

@login_required
def recipe_ingredient_add(request, recipe_pk):
    """Agrega un ingrediente a una receta"""
    recipe = get_object_or_404(Recipe, pk=recipe_pk, user=request.user)
    
    if request.method == 'POST':
        ingredient_id = request.POST.get('ingredient')
        quantity = request.POST.get('quantity')
        unit_id = request.POST.get('unit')
        notes = request.POST.get('notes', '')
        
        if ingredient_id and quantity and unit_id:
            # Verificar que el ingrediente pertenezca al usuario
            ingredient = get_object_or_404(Ingredient, pk=ingredient_id, user=request.user)
            
            # Validar que la unidad sea compatible con el ingrediente
            available_units = ingredient.get_available_units()
            
            if not available_units.filter(pk=unit_id).exists():
                messages.error(request, 'La unidad seleccionada no es compatible con este ingrediente.')
                return redirect('recipes:recipe_ingredient_add', recipe_pk=recipe_pk)
            
            # Obtener el último order
            last_order = recipe.recipe_ingredients.count()
            
            RecipeIngredient.objects.create(
                recipe=recipe,
                ingredient_id=ingredient_id,
                quantity=quantity,
                unit_id=unit_id,
                notes=notes,
                order=last_order + 1
            )
            messages.success(request, 'Ingrediente agregado a la receta.')
            return redirect('recipes:recipe_detail', pk=recipe_pk)
        else:
            messages.error(request, 'Por favor completa todos los campos requeridos.')
    
    # Solo mostrar ingredientes del usuario
    ingredients = Ingredient.objects.filter(
        user=request.user
    ).select_related('default_unit', 'default_unit__unit_type')
    unit_types = UnitType.objects.prefetch_related('units').all()
    
    context = {
        'recipe': recipe,
        'ingredients': ingredients,
        'unit_types': unit_types,
    }
    return render(request, 'recipes/recipe_ingredient_form.html', context)


@login_required
def recipe_ingredient_edit(request, pk):
    """Edita un ingrediente de una receta"""
    recipe_ingredient = get_object_or_404(RecipeIngredient, pk=pk)
    recipe = recipe_ingredient.recipe
    
    # Verificar que la receta pertenezca al usuario
    if recipe.user != request.user:
        messages.error(request, 'Acción no permitida.')
        return redirect('recipes:recipe_list')
    
    if request.method == 'POST':
        ingredient_id = request.POST.get('ingredient')
        quantity = request.POST.get('quantity')
        unit_id = request.POST.get('unit')
        notes = request.POST.get('notes', '')
        
        # Verificar que el ingrediente pertenezca al usuario
        ingredient = get_object_or_404(Ingredient, pk=ingredient_id, user=request.user)
        
        # Validar que la unidad sea compatible con el ingrediente
        available_units = ingredient.get_available_units()
        
        if not available_units.filter(pk=unit_id).exists():
            messages.error(request, 'La unidad seleccionada no es compatible con este ingrediente.')
            return redirect('recipes:recipe_ingredient_edit', pk=pk)
        
        recipe_ingredient.ingredient_id = ingredient_id
        recipe_ingredient.quantity = quantity
        recipe_ingredient.unit_id = unit_id
        recipe_ingredient.notes = notes
        recipe_ingredient.save()
        
        messages.success(request, 'Ingrediente actualizado.')
        return redirect('recipes:recipe_detail', pk=recipe.pk)
    
    # Solo mostrar ingredientes del usuario
    ingredients = Ingredient.objects.filter(
        user=request.user
    ).select_related('default_unit', 'default_unit__unit_type')
    unit_types = UnitType.objects.prefetch_related('units').all()
    
    context = {
        'recipe': recipe,
        'recipe_ingredient': recipe_ingredient,
        'ingredients': ingredients,
        'unit_types': unit_types,
    }
    return render(request, 'recipes/recipe_ingredient_form.html', context)


@login_required
def recipe_ingredient_delete(request, pk):
    """Elimina un ingrediente de una receta"""
    recipe_ingredient = get_object_or_404(RecipeIngredient, pk=pk)
    recipe_pk = recipe_ingredient.recipe.pk
    
    # Verificar que la receta pertenezca al usuario
    if recipe_ingredient.recipe.user != request.user:
        messages.error(request, 'Acción no permitida.')
        return redirect('recipes:recipe_list')
    
    if request.method == 'POST':
        recipe_ingredient.delete()
        messages.success(request, 'Ingrediente eliminado de la receta.')
    
    return redirect('recipes:recipe_detail', pk=recipe_pk)


# ========== REGISTRO DE PRODUCCIÓN ==========

@login_required
def production_log_create(request, recipe_pk):
    """Crea un registro de producción"""
    recipe = get_object_or_404(Recipe, pk=recipe_pk, user=request.user)
    
    if request.method == 'POST':
        production_date_str = request.POST.get('production_date')
        production_date = datetime.strptime(production_date_str, "%Y-%m-%d").date()
        quantity_produced = request.POST.get('quantity_produced')
        allocated_fixed_cost = request.POST.get('allocated_fixed_cost') or '0'
        notes = request.POST.get('notes', '')
        
        if production_date and quantity_produced:
            # Calcular costo de ingredientes por porción
            cost_per_serving = recipe.get_cost_per_serving()
            
            # Calcular costo total de ingredientes para la cantidad producida
            quantity = int(quantity_produced)
            total_ingredient_cost = cost_per_serving * Decimal(str(quantity))
            
            # Convertir strings vacíos a 0
            if not allocated_fixed_cost or allocated_fixed_cost.strip() == '':
                allocated_fixed_cost = '0'
            
            production_log = RecipeProductionLog.objects.create(
                recipe=recipe,
                production_date=production_date,
                quantity_produced=quantity,
                total_ingredient_cost=total_ingredient_cost,
                allocated_fixed_cost=allocated_fixed_cost,
                notes=notes
            )
            
            messages.success(request, 'Producción registrada exitosamente. Ahora puedes agregar viajes de transporte.')
            return redirect('recipes:production_log_detail', pk=production_log.pk)
        else:
            messages.error(request, 'Por favor completa todos los campos requeridos.')
    
    # Calcular costos estimados
    cost_per_serving = recipe.get_cost_per_serving()
    
    context = {
        'recipe': recipe,
        'cost_per_serving': cost_per_serving,
        'today': datetime.now().strftime('%Y-%m-%d'),
    }
    return render(request, 'recipes/production_log_form.html', context)


@login_required
def production_log_detail(request, pk):
    """Muestra el detalle de un log de producción con sus viajes y costos variables"""
    from costs.models import TransportConfig, VariableCostItem
    
    production_log = get_object_or_404(RecipeProductionLog, pk=pk)
    
    # Verificar que la receta pertenezca al usuario
    if production_log.recipe.user != request.user:
        messages.error(request, 'Acción no permitida.')
        return redirect('recipes:recipe_list')
    
    transport_costs = production_log.transport_costs.all().select_related('transport_config__efficiency_unit')
    variable_costs = production_log.variable_costs.all().select_related('variable_cost_item')
    
    # Solo mostrar configuraciones y costos del usuario
    transport_configs = TransportConfig.objects.filter(
        user=request.user,
        is_active=True
    ).select_related('efficiency_unit')
    
    variable_cost_items = VariableCostItem.objects.filter(
        user=request.user,
        is_active=True
    )
    
    # Calcular totales
    total_transport = production_log.get_total_transport_cost()
    total_variable = production_log.get_total_variable_cost()
    
    context = {
        'production_log': production_log,
        'transport_costs': transport_costs,
        'variable_costs': variable_costs,
        'transport_configs': transport_configs,
        'variable_cost_items': variable_cost_items,
        'total_transport': total_transport,
        'total_variable': total_variable,
        'today': datetime.now().strftime('%Y-%m-%d'),
    }
    return render(request, 'recipes/production_log_detail.html', context)


@login_required
def production_log_edit(request, pk):
    """Edita un registro de producción"""
    production_log = get_object_or_404(RecipeProductionLog, pk=pk)
    recipe = production_log.recipe
    
    # Verificar que la receta pertenezca al usuario
    if recipe.user != request.user:
        messages.error(request, 'Acción no permitida.')
        return redirect('recipes:recipe_list')
    
    if request.method == 'POST':
        production_log.production_date = request.POST.get('production_date')
        quantity_produced = request.POST.get('quantity_produced')
        
        # Recalcular el costo de ingredientes basado en la nueva cantidad
        cost_per_serving = recipe.get_cost_per_serving()
        production_log.quantity_produced = int(quantity_produced)
        production_log.total_ingredient_cost = cost_per_serving * Decimal(str(quantity_produced))
        
        # Manejar campos vacíos
        allocated_fixed_cost = request.POST.get('allocated_fixed_cost', '0')
        production_log.allocated_fixed_cost = allocated_fixed_cost if allocated_fixed_cost.strip() else '0'
        production_log.notes = request.POST.get('notes', '')
        production_log.save()
        
        messages.success(request, 'Producción actualizada exitosamente.')
        return redirect('recipes:production_log_detail', pk=pk)
    
    # Calcular costo por porción
    cost_per_serving = recipe.get_cost_per_serving()
    
    context = {
        'recipe': recipe,
        'production_log': production_log,
        'cost_per_serving': cost_per_serving,
        'today': date.today().strftime("%Y-%m-%d"),
    }
    return render(request, 'recipes/production_log_form.html', context)


@login_required
def production_log_delete(request, pk):
    """Elimina un registro de producción"""
    production_log = get_object_or_404(RecipeProductionLog, pk=pk)
    recipe_pk = production_log.recipe.pk
    
    # Verificar que la receta pertenezca al usuario
    if production_log.recipe.user != request.user:
        messages.error(request, 'Acción no permitida.')
        return redirect('recipes:recipe_list')
    
    if request.method == 'POST':
        production_log.delete()
        messages.success(request, 'Registro de producción eliminado.')
    
    return redirect('recipes:recipe_detail', pk=recipe_pk)

@login_required
def production_log_add_transport(request, pk):
    """Agrega un viaje de transporte a un log de producción"""
    from costs.models import TransportCost, TransportConfig
    
    production_log = get_object_or_404(RecipeProductionLog, pk=pk)
    
    # Verificar que la receta pertenezca al usuario
    if production_log.recipe.user != request.user:
        messages.error(request, 'Acción no permitida.')
        return redirect('recipes:recipe_list')
    
    if request.method == 'POST':
        transport_config_id = request.POST.get('transport_config')
        distance_km = request.POST.get('distance_km')
        trip_date = request.POST.get('trip_date')
        notes = request.POST.get('notes', '')
        
        if transport_config_id and distance_km and trip_date:
            # Verificar que la configuración pertenezca al usuario
            transport_config = get_object_or_404(
                TransportConfig,
                pk=transport_config_id,
                user=request.user
            )
            
            transport_cost = TransportCost.objects.create(
                production_log=production_log,
                transport_config=transport_config,
                distance_km=Decimal(distance_km),
                trip_date=trip_date,
                notes=notes
            )
            
            # Recalcular costos del log
            production_log.recalculate_costs()
            
            messages.success(request, f'Viaje agregado. Costo: ${transport_cost.calculated_cost:.2f}')
            return redirect('recipes:production_log_detail', pk=pk)
        else:
            messages.error(request, 'Por favor completa todos los campos requeridos.')
    
    return redirect('recipes:production_log_detail', pk=pk)


@login_required
def production_log_delete_transport(request, log_pk, transport_pk):
    """Elimina un viaje de transporte de un log"""
    from costs.models import TransportCost
    
    production_log = get_object_or_404(RecipeProductionLog, pk=log_pk)
    
    # Verificar que la receta pertenezca al usuario
    if production_log.recipe.user != request.user:
        messages.error(request, 'Acción no permitida.')
        return redirect('recipes:recipe_list')
    
    transport_cost = get_object_or_404(TransportCost, pk=transport_pk, production_log=production_log)
    
    if request.method == 'POST':
        transport_cost.delete()
        
        # Recalcular costos del log
        production_log.recalculate_costs()
        
        messages.success(request, 'Viaje eliminado.')
    
    return redirect('recipes:production_log_detail', pk=log_pk)


@login_required
def production_log_add_variable_cost(request, pk):
    """Agrega un costo variable a un log de producción"""
    from costs.models import ProductionVariableCost, VariableCostItem
    
    production_log = get_object_or_404(RecipeProductionLog, pk=pk)
    
    # Verificar que la receta pertenezca al usuario
    if production_log.recipe.user != request.user:
        messages.error(request, 'Acción no permitida.')
        return redirect('recipes:recipe_list')
    
    if request.method == 'POST':
        variable_cost_item_id = request.POST.get('variable_cost_item')
        quantity = request.POST.get('quantity')
        notes = request.POST.get('notes', '')
        
        if variable_cost_item_id and quantity:
            # Verificar que el item pertenezca al usuario
            variable_item = get_object_or_404(
                VariableCostItem,
                pk=variable_cost_item_id,
                user=request.user
            )
            
            # Usar el precio actual del item
            variable_cost = ProductionVariableCost.objects.create(
                production_log=production_log,
                variable_cost_item=variable_item,
                quantity=Decimal(quantity),
                unit_price_at_use=variable_item.unit_price,
                notes=notes
            )
            
            # Recalcular costos del log
            production_log.recalculate_costs()
            
            messages.success(request, f'Costo variable agregado. Total: ${variable_cost.calculated_cost:.2f}')
            return redirect('recipes:production_log_detail', pk=pk)
        else:
            messages.error(request, 'Por favor completa todos los campos requeridos.')
    
    return redirect('recipes:production_log_detail', pk=pk)


@login_required
def production_log_delete_variable_cost(request, log_pk, variable_pk):
    """Elimina un costo variable de un log"""
    from costs.models import ProductionVariableCost
    
    production_log = get_object_or_404(RecipeProductionLog, pk=log_pk)
    
    # Verificar que la receta pertenezca al usuario
    if production_log.recipe.user != request.user:
        messages.error(request, 'Acción no permitida.')
        return redirect('recipes:recipe_list')
    
    variable_cost = get_object_or_404(ProductionVariableCost, pk=variable_pk, production_log=production_log)
    
    if request.method == 'POST':
        variable_cost.delete()
        
        # Recalcular costos del log
        production_log.recalculate_costs()
        
        messages.success(request, 'Costo variable eliminado.')
    
    return redirect('recipes:production_log_detail', pk=log_pk)