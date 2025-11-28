from django.db import models
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from recipes.models import Recipe
from decimal import Decimal
from django.contrib.auth.models import User

class EfficiencyUnit(models.Model):
    """Unidades de eficiencia de combustible"""
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    conversion_factor = models.DecimalField(
        max_digits=10, 
        decimal_places=6,
        help_text='Factor de conversión a km/L'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Unidad de Eficiencia'
        verbose_name_plural = 'Unidades de Eficiencia'
        ordering = ['name']

class TransportConfig(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='transport_configs',
        help_text='Usuario propietario de esta configuración'
    )
    vehicle_name = models.CharField(max_length=100, help_text='Nombre del vehículo')
    fuel_efficiency = models.DecimalField(max_digits=8, decimal_places=2, help_text='Eficiencia del combustible')
    efficiency_unit = models.ForeignKey(
        'EfficiencyUnit', 
        on_delete=models.PROTECT,
        related_name='transport_configs'
    )
    fuel_price_per_liter = models.DecimalField(max_digits=6, decimal_places=2, help_text='Precio por litro de combustible')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.vehicle_name} - {self.fuel_efficiency} {self.efficiency_unit.name}"
    
    def calculate_fuel_cost(self, distance_km):
        """Calcula el costo de combustible para una distancia en kilómetros"""
        from decimal import Decimal
        
        distance = Decimal(str(distance_km))
        efficiency = Decimal(str(self.fuel_efficiency))
        price = Decimal(str(self.fuel_price_per_liter))
        conversion_factor = self.efficiency_unit.conversion_factor
        
        # Convertir a km/L usando el factor de conversión
        km_per_liter = efficiency * conversion_factor
        
        # Si el factor es negativo, significa que es consumo (L/100km)
        if conversion_factor < 0:
            liters_used = (distance / Decimal('100')) * efficiency
        else:
            liters_used = distance / km_per_liter
        
        return liters_used * price

    class Meta:
        verbose_name = 'Configuración de Transporte'
        verbose_name_plural = 'Configuraciones de Transporte'
        ordering = ['-is_active', 'vehicle_name']
        # AGREGAR para evitar duplicados por usuario
        unique_together = [['user', 'vehicle_name']]

class TransportCost(models.Model):
    production_log = models.ForeignKey(
        'recipes.RecipeProductionLog', 
        on_delete=models.CASCADE, 
        related_name='transport_costs',
        null=True,
        blank=True
    )
    transport_config = models.ForeignKey(TransportConfig, on_delete=models.CASCADE)
    distance_km = models.DecimalField(max_digits=8, decimal_places=2, help_text='Distancia recorrida en kilómetros')
    calculated_cost = models.DecimalField(max_digits=10, decimal_places=2, editable=False)
    trip_date = models.DateField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        # Calcular costo usando el método del TransportConfig
        if self.distance_km and self.transport_config:
            self.calculated_cost = self.transport_config.calculate_fuel_cost(self.distance_km)
        super().save(*args, **kwargs)

    def __str__(self):
        if self.production_log:
            return f"{self.production_log.recipe.name} - {self.trip_date} - ${self.calculated_cost}"
        return f"Viaje {self.trip_date} - ${self.calculated_cost}"

    class Meta:
        verbose_name = 'Costo de Transporte'
        verbose_name_plural = 'Costos de Transporte'
        ordering = ['-trip_date']


# Señal para recalcular el ProductionLog cuando se guarda o borra un TransportCost
@receiver(post_save, sender=TransportCost)
@receiver(post_delete, sender=TransportCost)
def recalculate_production_log_on_transport_change(sender, instance, **kwargs):
    """Recalcula los costos del ProductionLog cuando cambia un TransportCost"""
    if instance.production_log:
        instance.production_log.recalculate_costs()


class FixedCostType(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='fixed_cost_types',
        help_text='Usuario propietario de este tipo de costo'
    )
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Tipo de Costo Fijo'
        verbose_name_plural = 'Tipos de Costos Fijos'
        ordering = ['name']
        # AGREGAR para evitar duplicados por usuario
        unique_together = [['user', 'name']]


class FixedCost(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='fixed_costs',
        help_text='Usuario propietario de este costo fijo'
    )
    fixed_cost_type = models.ForeignKey(FixedCostType, on_delete=models.CASCADE, related_name='costs')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    month = models.DateField(help_text='Primer día del mes')
    payment_date = models.DateField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.fixed_cost_type.name} - {self.month.strftime('%B %Y')} - ${self.amount}"

    class Meta:
        verbose_name = 'Costo Fijo'
        verbose_name_plural = 'Costos Fijos'
        ordering = ['-month', 'fixed_cost_type__name']


class RecipeFixedCostAllocation(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='fixed_cost_allocations')
    month = models.DateField(help_text='Primer día del mes')
    total_recipes_made = models.IntegerField(help_text='Veces que se produjo esta receta')
    allocated_fixed_cost = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.recipe.name} - {self.month.strftime('%B %Y')} - ${self.allocated_fixed_cost}"

    class Meta:
        verbose_name = 'Distribución de Costo Fijo'
        verbose_name_plural = 'Distribuciones de Costos Fijos'
        ordering = ['-month', 'recipe__name']
        unique_together = ['recipe', 'month']

class VariableCostItem(models.Model):
    """Catálogo de items de costos variables (empaque, listón, moño, etc.)"""
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='variable_cost_items',
        help_text='Usuario propietario de este item'
    )
    name = models.CharField(max_length=100, unique=True, help_text='Nombre del item (ej: Caja de cartón, Listón, Moño)')
    description = models.TextField(blank=True)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, help_text='Precio por unidad')
    unit_name = models.CharField(max_length=50, default='pieza', help_text='Nombre de la unidad (pieza, metro, etc.)')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - ${self.unit_price}/{self.unit_name}"

    class Meta:
        verbose_name = 'Item de Costo Variable'
        verbose_name_plural = 'Items de Costos Variables'
        ordering = ['name']
        # AGREGAR para evitar duplicados por usuario
        unique_together = [['user', 'name']]


class ProductionVariableCost(models.Model):
    """Costos variables asignados a una producción específica"""
    production_log = models.ForeignKey(
        'recipes.RecipeProductionLog',
        on_delete=models.CASCADE,
        related_name='variable_costs'
    )
    variable_cost_item = models.ForeignKey(
        VariableCostItem,
        on_delete=models.PROTECT,
        related_name='production_usages'
    )
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text='Cantidad utilizada'
    )
    unit_price_at_use = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text='Precio unitario al momento del uso'
    )
    calculated_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        editable=False
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        # Calcular costo total
        if self.quantity and self.unit_price_at_use:
            self.calculated_cost = Decimal(str(self.quantity)) * Decimal(str(self.unit_price_at_use))
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.production_log.recipe.name} - {self.variable_cost_item.name} - ${self.calculated_cost}"

    class Meta:
        verbose_name = 'Costo Variable de Producción'
        verbose_name_plural = 'Costos Variables de Producción'
        ordering = ['-created_at']


# Señal para recalcular el ProductionLog cuando se guarda o borra un ProductionVariableCost
@receiver(post_save, sender=ProductionVariableCost)
@receiver(post_delete, sender=ProductionVariableCost)
def recalculate_production_log_on_variable_cost_change(sender, instance, **kwargs):
    """Recalcula los costos del ProductionLog cuando cambia un ProductionVariableCost"""
    if instance.production_log:
        instance.production_log.recalculate_costs()

# AGREGAR al final del archivo costs/models.py, después de las señales existentes

@receiver(post_save, sender=FixedCost)
@receiver(post_delete, sender=FixedCost)
def recalculate_productions_on_fixed_cost_change(sender, instance, **kwargs):
    """
    Cuando se crea, modifica o elimina un costo fijo,
    recalcula automáticamente todas las producciones de ese mes
    """
    from recipes.models import RecipeProductionLog
    from datetime import timedelta
    
    # Obtener primer y último día del mes
    first_day = instance.month.replace(day=1)
    if first_day.month == 12:
        last_day = first_day.replace(year=first_day.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        last_day = first_day.replace(month=first_day.month + 1, day=1) - timedelta(days=1)
    
    # Obtener todas las producciones del mes
    month_productions = RecipeProductionLog.objects.filter(
        production_date__gte=first_day,
        production_date__lte=last_day
    )
    
    # Recalcular cada producción
    for production in month_productions:
        production.recalculate_costs()


@receiver(post_save, sender='recipes.RecipeProductionLog')
@receiver(post_delete, sender='recipes.RecipeProductionLog')
def recalculate_other_productions_on_production_change(sender, instance, **kwargs):
    """
    Cuando se crea o elimina una producción, recalcula las demás producciones del mes
    porque cambia la proporción de distribución de costos fijos
    """
    from recipes.models import RecipeProductionLog
    from datetime import timedelta
    
    # Evitar loops infinitos - solo recalcular si fue un cambio manual (no desde recalculate_costs)
    if hasattr(instance, '_skip_recalculate'):
        return
    
    # Obtener primer y último día del mes
    first_day = instance.production_date.replace(day=1)
    if first_day.month == 12:
        last_day = first_day.replace(year=first_day.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        last_day = first_day.replace(month=first_day.month + 1, day=1) - timedelta(days=1)
    
    # Obtener todas las producciones del mes EXCEPTO la actual
    month_productions = RecipeProductionLog.objects.filter(
        production_date__gte=first_day,
        production_date__lte=last_day
    ).exclude(pk=instance.pk)
    
    # Recalcular cada producción
    for production in month_productions:
        production._skip_recalculate = True  # Evitar cadena de recalculaciones
        production.recalculate_costs()
        delattr(production, '_skip_recalculate')