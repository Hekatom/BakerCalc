from django.db import models
from ingredients.models import Ingredient, Unit
from decimal import Decimal
from datetime import timedelta
from django.contrib.auth.models import User

class Recipe(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='recipes',
        help_text='Usuario propietario de esta receta'
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    servings = models.IntegerField(default=1)
    preparation_time = models.IntegerField(help_text='Tiempo en minutos', null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    def get_total_ingredient_cost(self):
        """Calcula el costo total de ingredientes"""
        total = Decimal('0')
        for recipe_ingredient in self.recipe_ingredients.all():
            if recipe_ingredient.cost_calculated:
                total += recipe_ingredient.cost_calculated
        return total

    def get_cost_per_serving(self):
        """Calcula el costo por porción"""
        total_cost = self.get_total_ingredient_cost()
        if self.servings > 0:
            return total_cost / Decimal(str(self.servings))
        return Decimal('0')

    class Meta:
        verbose_name = 'Receta'
        verbose_name_plural = 'Recetas'
        ordering = ['name']
        # AGREGAR para evitar duplicados por usuario
        unique_together = [['user', 'name']]


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='recipe_ingredients')
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=10, decimal_places=3)
    unit = models.ForeignKey(Unit, on_delete=models.CASCADE)
    cost_calculated = models.DecimalField(max_digits=10, decimal_places=2, editable=False, default=0)
    notes = models.CharField(max_length=200, blank=True)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        # Calcular costo automáticamente
        if self.ingredient and self.quantity and self.unit:
            active_price = self.ingredient.get_active_price()
            if active_price:
                quantity_in_base = Decimal(str(self.quantity)) * Decimal(str(self.unit.conversion_to_base))
                self.cost_calculated = quantity_in_base * active_price.price_per_base_unit
            else:
                self.cost_calculated = Decimal('0')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.recipe.name} - {self.ingredient.name}"

    class Meta:
        verbose_name = 'Ingrediente de Receta'
        verbose_name_plural = 'Ingredientes de Recetas'
        ordering = ['order', 'ingredient__name']


class RecipeProductionLog(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='production_logs')
    production_date = models.DateField()
    quantity_produced = models.IntegerField(help_text='Cantidad de unidades producidas')
    total_ingredient_cost = models.DecimalField(max_digits=10, decimal_places=2)
    allocated_fixed_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_cost = models.DecimalField(max_digits=10, decimal_places=2, editable=False)
    cost_per_unit = models.DecimalField(max_digits=10, decimal_places=2, editable=False)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def get_total_transport_cost(self):
        """Calcula el total de costos de transporte de este log"""
        from django.db.models import Sum
        total = self.transport_costs.aggregate(Sum('calculated_cost'))['calculated_cost__sum']
        return total or Decimal('0')

    def get_total_variable_cost(self):
        """Calcula el total de costos variables de este log"""
        from django.db.models import Sum
        total = self.variable_costs.aggregate(Sum('calculated_cost'))['calculated_cost__sum']
        return total or Decimal('0')
    
    def get_automatic_fixed_cost(self):
        """
        Calcula automáticamente el costo fijo prorrateado para esta producción.
        
        Lógica:
        1. Obtiene todos los costos fijos del mes de esta producción
        2. Obtiene todas las producciones del mismo mes
        3. Distribuye proporcionalmente según quantity_produced
        """
        from costs.models import FixedCost
        from django.db.models import Sum
        
        # Obtener primer y último día del mes de esta producción
        first_day = self.production_date.replace(day=1)
        if self.production_date.month == 12:
            last_day = first_day.replace(year=first_day.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            last_day = first_day.replace(month=first_day.month + 1, day=1) - timedelta(days=1)
        
        # Obtener total de costos fijos del mes
        total_fixed_costs = FixedCost.objects.filter(
            month__gte=first_day,
            month__lte=last_day
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        
        if total_fixed_costs == 0:
            return Decimal('0')
        
        # Obtener total de unidades producidas en el mes (excluyendo esta producción si está siendo creada)
        month_productions = RecipeProductionLog.objects.filter(
            production_date__gte=first_day,
            production_date__lte=last_day
        )
        
        # Excluir la producción actual si ya existe (para evitar contar dos veces al actualizar)
        if self.pk:
            month_productions = month_productions.exclude(pk=self.pk)
        
        total_units_month = month_productions.aggregate(
            total=Sum('quantity_produced')
        )['total'] or 0
        
        # Sumar las unidades de esta producción
        total_units_month += self.quantity_produced or 0
        
        if total_units_month == 0:
            return Decimal('0')
        
        # Calcular proporción para esta producción
        proportion = Decimal(str(self.quantity_produced or 0)) / Decimal(str(total_units_month))
        allocated_cost = total_fixed_costs * proportion
        
        return allocated_cost

    def recalculate_costs(self):
        """Recalcula todos los costos automáticamente"""
        transport_cost = self.get_total_transport_cost()
        variable_cost = self.get_total_variable_cost()
        fixed_cost = self.get_automatic_fixed_cost()
        
        self.total_cost = (
            Decimal(str(self.total_ingredient_cost)) + 
            transport_cost +
            variable_cost +
            fixed_cost
        )
        
        quantity = int(self.quantity_produced) if self.quantity_produced else 0
        if quantity > 0:
            self.cost_per_unit = self.total_cost / Decimal(str(quantity))
        else:
            self.cost_per_unit = Decimal('0')
        
        # Usar update para evitar loops infinitos
        RecipeProductionLog.objects.filter(pk=self.pk).update(
            allocated_fixed_cost=fixed_cost,
            total_cost=self.total_cost,
            cost_per_unit=self.cost_per_unit
        )

    def save(self, *args, **kwargs):
        # Si no viene el costo de ingredientes, recalcularlo
        if not self.total_ingredient_cost:
            cost_per_unit = self.recipe.get_total_ingredient_cost()
            self.total_ingredient_cost = cost_per_unit * Decimal(str(self.quantity_produced or 0))
        
        # Calcular costos fijos automáticamente
        fixed_cost = self.get_automatic_fixed_cost()
        
        # En el primer save, calcular solo ingredientes + fixed
        self.total_cost = (
            Decimal(str(self.total_ingredient_cost)) + 
            fixed_cost
        )
        
        quantity = int(self.quantity_produced) if self.quantity_produced else 0
        if quantity > 0:
            self.cost_per_unit = self.total_cost / Decimal(str(quantity))
        else:
            self.cost_per_unit = Decimal('0')
        
        # Guardar allocated_fixed_cost calculado
        self.allocated_fixed_cost = fixed_cost
        
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.recipe.name} - {self.production_date}"

    class Meta:
        verbose_name = 'Registro de Producción'
        verbose_name_plural = 'Registros de Producción'
        ordering = ['-production_date']