from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Ingredient, Unit, UnitType, IngredientPrice
from datetime import datetime

# ========== INGREDIENTES ==========

@login_required
def ingredient_list(request):
    """Lista todos los ingredientes del usuario"""
    ingredients = Ingredient.objects.filter(
        user=request.user
    ).select_related('default_unit', 'default_unit__unit_type')
    
    # Filtro por categoría
    category = request.GET.get('category')
    if category:
        ingredients = ingredients.filter(category=category)
    
    context = {
        'ingredients': ingredients,
        'categories': Ingredient.CATEGORY_CHOICES,
        'selected_category': category,
    }
    return render(request, 'ingredients/ingredient_list.html', context)


@login_required
def ingredient_create(request):
    """Crea un nuevo ingrediente"""
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        category = request.POST.get('category')
        default_unit_id = request.POST.get('default_unit')
        
        if not default_unit_id:
            messages.error(request, 'Debe especificar una unidad por defecto.')
        elif name and category:
            ingredient = Ingredient.objects.create(
                user=request.user,
                name=name,
                description=description,
                category=category,
                default_unit_id=default_unit_id
            )
            messages.success(request, f'Ingrediente "{ingredient.name}" creado exitosamente.')
            return redirect('ingredients:ingredient_detail', pk=ingredient.pk)
        else:
            messages.error(request, 'Por favor completa todos los campos requeridos.')
    
    # Obtener unidades agrupadas por tipo
    unit_types = UnitType.objects.prefetch_related('units').all()
    
    context = {
        'unit_types': unit_types,
        'categories': Ingredient.CATEGORY_CHOICES,
    }
    return render(request, 'ingredients/ingredient_form.html', context)


@login_required
def ingredient_edit(request, pk):
    """Edita un ingrediente existente"""
    ingredient = get_object_or_404(Ingredient, pk=pk, user=request.user)
    
    if request.method == 'POST':
        default_unit_id = request.POST.get('default_unit')
        
        if not default_unit_id:
            messages.error(request, 'Debe especificar una unidad por defecto.')
        else:
            ingredient.name = request.POST.get('name')
            ingredient.description = request.POST.get('description', '')
            ingredient.category = request.POST.get('category')
            ingredient.default_unit_id = default_unit_id
            ingredient.save()
            
            messages.success(request, f'Ingrediente "{ingredient.name}" actualizado exitosamente.')
            return redirect('ingredients:ingredient_detail', pk=ingredient.pk)
    
    # Obtener unidades agrupadas por tipo
    unit_types = UnitType.objects.prefetch_related('units').all()
    
    context = {
        'ingredient': ingredient,
        'unit_types': unit_types,
        'categories': Ingredient.CATEGORY_CHOICES,
    }
    return render(request, 'ingredients/ingredient_form.html', context)


@login_required
def ingredient_detail(request, pk):
    """Muestra el detalle de un ingrediente"""
    ingredient = get_object_or_404(Ingredient, pk=pk, user=request.user)
    prices = ingredient.prices.all().order_by('-purchase_date')
    active_price = ingredient.get_active_price()
    
    context = {
        'ingredient': ingredient,
        'prices': prices,
        'active_price': active_price,
    }
    return render(request, 'ingredients/ingredient_detail.html', context)


@login_required
def ingredient_delete(request, pk):
    """Elimina un ingrediente"""
    ingredient = get_object_or_404(Ingredient, pk=pk, user=request.user)
    
    if request.method == 'POST':
        name = ingredient.name
        ingredient.delete()
        messages.success(request, f'Ingrediente "{name}" eliminado exitosamente.')
        return redirect('ingredients:ingredient_list')
    
    return redirect('ingredients:ingredient_detail', pk=pk)


# ========== UNIDADES ==========

@login_required
def unit_list(request):
    """Lista todas las unidades de medida (globales)"""
    units = Unit.objects.all().select_related('unit_type').order_by('unit_type', 'name')
    unit_types = UnitType.objects.all()
    
    context = {
        'units': units,
        'unit_types': unit_types,
    }
    return render(request, 'ingredients/unit_list.html', context)


@login_required
def unit_create(request):
    """Crea una nueva unidad"""
    if request.method == 'POST':
        name = request.POST.get('name')
        abbreviation = request.POST.get('abbreviation')
        unit_type_id = request.POST.get('unit_type')
        conversion_to_base = request.POST.get('conversion_to_base')
        is_base = request.POST.get('is_base') == 'on'
        
        if name and abbreviation and unit_type_id and conversion_to_base:
            unit = Unit.objects.create(
                name=name,
                abbreviation=abbreviation,
                unit_type_id=unit_type_id,
                conversion_to_base=conversion_to_base,
                is_base=is_base
            )
            messages.success(request, f'Unidad "{unit.name}" creada exitosamente.')
            return redirect('ingredients:unit_list')
        else:
            messages.error(request, 'Por favor completa todos los campos requeridos.')
    
    unit_types = UnitType.objects.all()
    context = {
        'unit_types': unit_types,
    }
    return render(request, 'ingredients/unit_form.html', context)


@login_required
def unit_edit(request, pk):
    """Edita una unidad existente"""
    unit = get_object_or_404(Unit, pk=pk)
    
    if request.method == 'POST':
        unit.name = request.POST.get('name')
        unit.abbreviation = request.POST.get('abbreviation')
        unit.unit_type_id = request.POST.get('unit_type')
        unit.conversion_to_base = request.POST.get('conversion_to_base')
        unit.is_base = request.POST.get('is_base') == 'on'
        unit.save()
        
        messages.success(request, f'Unidad "{unit.name}" actualizada exitosamente.')
        return redirect('ingredients:unit_list')
    
    unit_types = UnitType.objects.all()
    context = {
        'unit': unit,
        'unit_types': unit_types,
    }
    return render(request, 'ingredients/unit_form.html', context)


@login_required
def unit_delete(request, pk):
    """Elimina una unidad"""
    unit = get_object_or_404(Unit, pk=pk)
    
    if request.method == 'POST':
        name = unit.name
        unit.delete()
        messages.success(request, f'Unidad "{name}" eliminada exitosamente.')
        return redirect('ingredients:unit_list')
    
    return redirect('ingredients:unit_list')


# ========== PRECIOS ==========

@login_required
def price_list(request):
    """Lista todos los precios de ingredientes del usuario"""
    prices = IngredientPrice.objects.filter(
        ingredient__user=request.user
    ).select_related('ingredient', 'unit').order_by('-purchase_date')
    
    # Filtro por ingrediente
    ingredient_id = request.GET.get('ingredient')
    if ingredient_id:
        prices = prices.filter(ingredient_id=ingredient_id)
    
    ingredients = Ingredient.objects.filter(user=request.user)
    
    context = {
        'prices': prices,
        'ingredients': ingredients,
        'selected_ingredient': ingredient_id,
    }
    return render(request, 'ingredients/price_list.html', context)


@login_required
def price_create(request):
    """Crea un nuevo precio"""
    if request.method == 'POST':
        ingredient_id = request.POST.get('ingredient')
        quantity = request.POST.get('quantity')
        unit_id = request.POST.get('unit')
        price = request.POST.get('price')
        purchase_date = request.POST.get('purchase_date')
        supplier = request.POST.get('supplier', '')
        is_active = request.POST.get('is_active') == 'on'
        
        if ingredient_id and quantity and unit_id and price and purchase_date:
            # Verificar que el ingrediente pertenezca al usuario
            ingredient = get_object_or_404(Ingredient, pk=ingredient_id, user=request.user)
            
            # Si este precio se marca como activo, desactivar otros precios del mismo ingrediente
            if is_active:
                IngredientPrice.objects.filter(ingredient_id=ingredient_id).update(is_active=False)
            
            price_obj = IngredientPrice.objects.create(
                ingredient_id=ingredient_id,
                quantity=quantity,
                unit_id=unit_id,
                price=price,
                purchase_date=purchase_date,
                supplier=supplier,
                is_active=is_active
            )
            messages.success(request, 'Precio registrado exitosamente.')
            return redirect('ingredients:ingredient_detail', pk=ingredient_id)
        else:
            messages.error(request, 'Por favor completa todos los campos requeridos.')
    
    ingredients = Ingredient.objects.filter(
        user=request.user
    ).select_related('default_unit', 'default_unit__unit_type')
    unit_types = UnitType.objects.prefetch_related('units').all()
    
    context = {
        'ingredients': ingredients,
        'unit_types': unit_types,
        'today': datetime.now().strftime('%Y-%m-%d'),
    }
    return render(request, 'ingredients/price_form.html', context)


@login_required
def price_edit(request, pk):
    """Edita un precio existente"""
    price_obj = get_object_or_404(IngredientPrice, pk=pk)
    
    # Verificar que el ingrediente pertenezca al usuario
    if price_obj.ingredient.user != request.user:
        messages.error(request, 'Acción no permitida.')
        return redirect('ingredients:ingredient_list')
    
    if request.method == 'POST':
        ingredient_id = request.POST.get('ingredient')
        
        # Verificar que el nuevo ingrediente también pertenezca al usuario
        ingredient = get_object_or_404(Ingredient, pk=ingredient_id, user=request.user)
        
        price_obj.ingredient_id = ingredient_id
        price_obj.quantity = request.POST.get('quantity')
        price_obj.unit_id = request.POST.get('unit')
        price_obj.price = request.POST.get('price')
        price_obj.purchase_date = request.POST.get('purchase_date')
        price_obj.supplier = request.POST.get('supplier', '')
        is_active = request.POST.get('is_active') == 'on'
        
        # Si se marca como activo, desactivar otros
        if is_active and not price_obj.is_active:
            IngredientPrice.objects.filter(ingredient=price_obj.ingredient).exclude(pk=pk).update(is_active=False)
        
        price_obj.is_active = is_active
        price_obj.save()
        
        messages.success(request, 'Precio actualizado exitosamente.')
        return redirect('ingredients:ingredient_detail', pk=price_obj.ingredient.pk)
    
    ingredients = Ingredient.objects.filter(
        user=request.user
    ).select_related('default_unit', 'default_unit__unit_type')
    unit_types = UnitType.objects.prefetch_related('units').all()
    
    context = {
        'price': price_obj,
        'ingredients': ingredients,
        'unit_types': unit_types,
        'today': datetime.now().strftime('%Y-%m-%d'),
    }
    return render(request, 'ingredients/price_form.html', context)


@login_required
def price_delete(request, pk):
    """Elimina un precio"""
    price_obj = get_object_or_404(IngredientPrice, pk=pk)
    
    # Verificar que el ingrediente pertenezca al usuario
    if price_obj.ingredient.user != request.user:
        messages.error(request, 'Acción no permitida.')
        return redirect('ingredients:ingredient_list')
    
    ingredient_id = price_obj.ingredient.pk
    
    if request.method == 'POST':
        price_obj.delete()
        messages.success(request, 'Precio eliminado exitosamente.')
        return redirect('ingredients:ingredient_detail', pk=ingredient_id)
    
    return redirect('ingredients:ingredient_detail', pk=ingredient_id)


@login_required
def price_set_active(request, pk):
    """Marca un precio como activo"""
    price_obj = get_object_or_404(IngredientPrice, pk=pk)
    
    # Verificar que el ingrediente pertenezca al usuario
    if price_obj.ingredient.user != request.user:
        messages.error(request, 'Acción no permitida.')
        return redirect('ingredients:ingredient_list')
    
    if request.method == 'POST':
        # Desactivar todos los precios del ingrediente
        IngredientPrice.objects.filter(ingredient=price_obj.ingredient).update(is_active=False)
        # Activar este precio
        price_obj.is_active = True
        price_obj.save()
        
        messages.success(request, 'Precio marcado como activo.')
    
    return redirect('ingredients:ingredient_detail', pk=price_obj.ingredient.pk)