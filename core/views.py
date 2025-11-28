from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Avg, Q, F
from datetime import datetime, timedelta
from decimal import Decimal
from ingredients.models import Ingredient, IngredientPrice
from recipes.models import Recipe, RecipeProductionLog, RecipeIngredient
from costs.models import FixedCost, TransportCost, TransportConfig
import json
from django.http import JsonResponse

@login_required
def dashboard(request):
    """Vista principal del dashboard - Filtrado por usuario"""
    
    # Estadísticas generales del usuario
    total_ingredients = Ingredient.objects.filter(user=request.user).count()
    total_recipes = Recipe.objects.filter(user=request.user).count()
    total_productions = RecipeProductionLog.objects.filter(recipe__user=request.user).count()
    
    # Producciones del mes actual
    today = datetime.now()
    first_day = today.replace(day=1)
    productions_this_month = RecipeProductionLog.objects.filter(
        recipe__user=request.user,
        production_date__gte=first_day
    )
    
    # Costos del mes
    total_ingredient_cost = productions_this_month.aggregate(
        total=Sum('total_ingredient_cost')
    )['total'] or Decimal('0')
    
    # Calcular transporte sumando desde la relación
    total_transport_cost = Decimal('0')
    for prod in productions_this_month:
        total_transport_cost += prod.get_total_transport_cost()
    
    total_fixed_cost = productions_this_month.aggregate(
        total=Sum('allocated_fixed_cost')
    )['total'] or Decimal('0')
    
    total_cost_month = total_ingredient_cost + total_transport_cost + total_fixed_cost
    
    # Recetas más producidas (últimos 30 días)
    thirty_days_ago = today - timedelta(days=30)
    top_recipes = RecipeProductionLog.objects.filter(
        recipe__user=request.user,
        production_date__gte=thirty_days_ago
    ).values(
        'recipe__name'
    ).annotate(
        total_produced=Sum('quantity_produced'),
        total_cost=Sum('total_cost')
    ).order_by('-total_produced')[:5]
    
    # Ingredientes más usados (últimos 30 días)
    top_ingredients = RecipeIngredient.objects.filter(
        recipe__user=request.user,
        recipe__production_logs__production_date__gte=thirty_days_ago
    ).values(
        'ingredient__name',
        'ingredient__category'
    ).annotate(
        times_used=Count('recipe__production_logs'),
        total_cost=Sum('cost_calculated')
    ).order_by('-times_used')[:5]
    
    # Datos para gráfico de costos por mes (últimos 6 meses)
    months_data = []
    labels = []
    ingredient_data = []
    transport_data = []
    fixed_data = []
    
    for i in range(5, -1, -1):
        month_date = (today.replace(day=1) - timedelta(days=i*30)).replace(day=1)
        next_month = (month_date.replace(day=28) + timedelta(days=4)).replace(day=1)
        
        month_productions = RecipeProductionLog.objects.filter(
            recipe__user=request.user,
            production_date__gte=month_date,
            production_date__lt=next_month
        )
        
        month_ingredient = month_productions.aggregate(
            total=Sum('total_ingredient_cost')
        )['total'] or Decimal('0')
        
        # Transport para el mes
        month_transport = Decimal('0')
        for prod in month_productions:
            month_transport += prod.get_total_transport_cost()
        
        month_fixed = month_productions.aggregate(
            total=Sum('allocated_fixed_cost')
        )['total'] or Decimal('0')
        
        month_total = month_ingredient + month_transport + month_fixed
        
        months_data.append(float(month_total))
        ingredient_data.append(float(month_ingredient))
        transport_data.append(float(month_transport))
        fixed_data.append(float(month_fixed))
        labels.append(month_date.strftime('%b'))
    
    # Ingredientes sin precio activo
    ingredients_without_price = Ingredient.objects.filter(
        user=request.user
    ).exclude(
        prices__is_active=True
    ).count()
    
    # Costo promedio por unidad producida
    avg_cost_per_unit = productions_this_month.aggregate(
        avg=Avg('cost_per_unit')
    )['avg'] or Decimal('0')
    
    context = {
        'total_ingredients': total_ingredients,
        'total_recipes': total_recipes,
        'total_productions': total_productions,
        'ingredients_without_price': ingredients_without_price,
        'total_ingredient_cost': total_ingredient_cost,
        'total_transport_cost': total_transport_cost,
        'total_fixed_cost': total_fixed_cost,
        'total_cost_month': total_cost_month,
        'avg_cost_per_unit': avg_cost_per_unit,
        'top_recipes': top_recipes,
        'top_ingredients': top_ingredients,
        'chart_labels': json.dumps(labels),
        'chart_data': json.dumps(months_data),
        'chart_ingredient_data': json.dumps(ingredient_data),
        'chart_transport_data': json.dumps(transport_data),
        'chart_fixed_data': json.dumps(fixed_data),
    }
    
    return render(request, 'core/dashboard.html', context)


@login_required
def reports(request):
    """Vista de reportes con filtros avanzados - Filtrado por usuario"""
    
    # Obtener filtros
    selected_month = request.GET.get('month')
    selected_recipe = request.GET.get('recipe')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # Determinar rango de fechas
    if date_from and date_to:
        first_day = datetime.strptime(date_from, '%Y-%m-%d').date()
        last_day = datetime.strptime(date_to, '%Y-%m-%d').date()
        filter_type = 'range'
        display_period = f"{first_day.strftime('%d/%m/%Y')} - {last_day.strftime('%d/%m/%Y')}"
    elif selected_month:
        selected_date = datetime.strptime(selected_month, '%Y-%m')
        first_day = selected_date.replace(day=1).date()
        last_day = (first_day.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        filter_type = 'month'
        display_period = selected_date.strftime('%B %Y')
    else:
        selected_date = datetime.now()
        first_day = selected_date.replace(day=1).date()
        last_day = (first_day.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        filter_type = 'month'
        display_period = selected_date.strftime('%B %Y')
    
    # Producciones del período - FILTRADAS POR USUARIO
    productions = RecipeProductionLog.objects.filter(
        recipe__user=request.user,
        production_date__gte=first_day,
        production_date__lte=last_day
    )
    
    # Filtrar por receta si se especifica
    if selected_recipe:
        productions = productions.filter(recipe_id=selected_recipe)
    
    productions = productions.select_related('recipe').order_by('-production_date')
    
    # Calcular totales incluyendo transporte
    total_ingredient = Decimal('0')
    total_transport = Decimal('0')
    total_fixed = Decimal('0')
    total_cost = Decimal('0')
    total_units = 0
    
    productions_list = []
    for prod in productions:
        transport_cost = prod.get_total_transport_cost()
        total_ingredient += prod.total_ingredient_cost
        total_transport += transport_cost
        total_fixed += prod.allocated_fixed_cost
        total_cost += prod.total_cost
        total_units += prod.quantity_produced
        
        # Agregar transport_cost al objeto para el template
        prod.transport_cost_calculated = transport_cost
        productions_list.append(prod)
    
    totals = {
        'total_ingredient': total_ingredient,
        'total_transport': total_transport,
        'total_fixed': total_fixed,
        'total_cost': total_cost,
        'total_units': total_units,
    }
    
    # Análisis por receta
    recipe_analysis = productions.values(
        'recipe__id',
        'recipe__name'
    ).annotate(
        total_units=Sum('quantity_produced'),
        total_cost=Sum('total_cost'),
        productions_count=Count('id'),
        avg_cost_per_unit=Avg('cost_per_unit')
    ).order_by('-total_cost')
    
    # Costos fijos del período - FILTRADOS POR USUARIO
    fixed_costs = FixedCost.objects.filter(
        user=request.user,
        month__gte=first_day,
        month__lte=last_day
    ).select_related('fixed_cost_type')
    
    total_fixed_costs_registered = fixed_costs.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0')
    
    # Lista de recetas para el filtro - SOLO DEL USUARIO
    all_recipes = Recipe.objects.filter(user=request.user).order_by('name')
    
    # Breakdown de ingredientes más costosos del período - FILTRADO POR USUARIO
    ingredient_breakdown = RecipeIngredient.objects.filter(
        recipe__user=request.user,
        recipe__production_logs__production_date__gte=first_day,
        recipe__production_logs__production_date__lte=last_day
    ).values(
        'ingredient__name',
        'ingredient__category'
    ).annotate(
        total_cost=Sum('cost_calculated'),
        times_used=Count('recipe__production_logs')
    ).order_by('-total_cost')[:10]
    
    context = {
        'selected_month': selected_month or first_day.strftime('%Y-%m'),
        'display_period': display_period,
        'filter_type': filter_type,
        'date_from': date_from or first_day.strftime('%Y-%m-%d'),
        'date_to': date_to or last_day.strftime('%Y-%m-%d'),
        'selected_recipe': selected_recipe,
        'productions': productions_list,
        'totals': totals,
        'recipe_analysis': recipe_analysis,
        'fixed_costs': fixed_costs,
        'total_fixed_costs_registered': total_fixed_costs_registered,
        'all_recipes': all_recipes,
        'ingredient_breakdown': ingredient_breakdown,
    }
    
    return render(request, 'core/reports.html', context)

@login_required
def cost_simulator(request):
    """Vista para simular costos de producción - Filtrado por usuario"""
    
    if request.method == 'POST':
        # Simulación AJAX
        recipe_id = request.POST.get('recipe_id')
        quantity = int(request.POST.get('quantity', 1))
        transport_distance = Decimal(request.POST.get('transport_distance', '0'))
        fixed_cost_allocation = Decimal(request.POST.get('fixed_cost_allocation', '0'))
        
        try:
            # Verificar que la receta pertenezca al usuario
            recipe = Recipe.objects.get(id=recipe_id, user=request.user)
            
            # Costo de ingredientes por unidad
            ingredient_cost_per_unit = recipe.get_total_ingredient_cost()
            total_ingredient_cost = ingredient_cost_per_unit * Decimal(str(quantity))
            
            # Costo de transporte (usando configuración activa del usuario)
            transport_cost = Decimal('0')
            if transport_distance > 0:
                active_config = TransportConfig.objects.filter(
                    user=request.user,
                    is_active=True
                ).first()
                if active_config:
                    transport_cost = active_config.calculate_fuel_cost(transport_distance)
            
            # Totales
            total_cost = total_ingredient_cost + transport_cost + fixed_cost_allocation
            cost_per_unit = total_cost / Decimal(str(quantity)) if quantity > 0 else Decimal('0')
            
            # Breakdown de ingredientes
            ingredients_breakdown = []
            for ri in recipe.recipe_ingredients.all():
                ingredients_breakdown.append({
                    'name': ri.ingredient.name,
                    'quantity': float(ri.quantity),
                    'unit': ri.unit.abbreviation,
                    'cost_per_unit': float(ri.cost_calculated),
                    'total_cost': float(ri.cost_calculated * quantity)
                })
            
            return JsonResponse({
                'success': True,
                'recipe_name': recipe.name,
                'quantity': quantity,
                'ingredient_cost_per_unit': float(ingredient_cost_per_unit),
                'total_ingredient_cost': float(total_ingredient_cost),
                'transport_cost': float(transport_cost),
                'fixed_cost_allocation': float(fixed_cost_allocation),
                'total_cost': float(total_cost),
                'cost_per_unit': float(cost_per_unit),
                'ingredients_breakdown': ingredients_breakdown
            })
        except Recipe.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Receta no encontrada'})
    
    # GET: Mostrar formulario - SOLO RECETAS Y CONFIGS DEL USUARIO
    recipes = Recipe.objects.filter(user=request.user).order_by('name')
    transport_configs = TransportConfig.objects.filter(user=request.user, is_active=True)
    
    context = {
        'recipes': recipes,
        'transport_configs': transport_configs,
    }
    
    return render(request, 'core/cost_simulator.html', context)