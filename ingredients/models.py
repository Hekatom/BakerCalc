from django.db import models
from django.core.exceptions import ValidationError
from decimal import Decimal
from django.contrib.auth.models import User

class UnitType(models.Model):
    name = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Tipo de Unidad'
        verbose_name_plural = 'Tipos de Unidades'
        ordering = ['name']


class Unit(models.Model):
    name = models.CharField(max_length=50)
    abbreviation = models.CharField(max_length=10)
    unit_type = models.ForeignKey(UnitType, on_delete=models.CASCADE, related_name='units')
    conversion_to_base = models.DecimalField(max_digits=10, decimal_places=6, default=1)
    is_base = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.abbreviation})"

    class Meta:
        verbose_name = 'Unidad de Medida'
        verbose_name_plural = 'Unidades de Medida'
        ordering = ['unit_type', 'name']


class Ingredient(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='ingredients',
        help_text='Usuario propietario de este ingrediente'
    )
    CATEGORY_CHOICES = [
        ('harinas', 'Harinas'),
        ('lacteos', 'Lácteos'),
        ('endulzantes', 'Endulzantes'),
        ('grasas', 'Grasas'),
        ('huevos', 'Huevos'),
        ('levaduras', 'Levaduras'),
        ('saborizantes', 'Saborizantes'),
        ('frutas', 'Frutas'),
        ('frutos_secos', 'Frutos Secos'),
        ('chocolates', 'Chocolates'),
        ('especias', 'Especias'),
        ('otros', 'Otros'),
    ]
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='otros')
    
    # Ahora solo una unidad por defecto, que determina el tipo
    default_unit = models.ForeignKey(
        Unit, 
        on_delete=models.SET_NULL, 
        null=True,
        related_name='default_for_ingredients',
        help_text='Unidad por defecto para este ingrediente. Determina el tipo de unidades permitidas.'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    def get_active_price(self):
        """Obtiene el precio activo más reciente"""
        return self.prices.filter(is_active=True).order_by('-purchase_date').first()

    def get_price_per_unit(self, unit):
        """
        Obtiene el precio por unidad específica.
        Convierte todo a unidad base y luego a la unidad solicitada.
        """
        active_price = self.get_active_price()
        if not active_price:
            return None
        
        # Solo convertir si las unidades son del mismo tipo
        if active_price.unit.unit_type != unit.unit_type:
            return None
        
        # El price_per_base_unit ya está en unidad base (g, ml o pz)
        # Convertir de unidad base a la unidad solicitada
        price_per_requested_unit = active_price.price_per_base_unit * Decimal(str(unit.conversion_to_base))
        
        return price_per_requested_unit
    
    def get_unit_type(self):
        """Retorna el tipo de unidad para este ingrediente"""
        if self.default_unit:
            return self.default_unit.unit_type
        return None

    def get_available_units(self):
        """
        Retorna las unidades disponibles para este ingrediente.
        - Si es tipo 'Unidad': solo retorna la misma unidad específica
        - Si es tipo 'Peso' o 'Volumen': retorna todas las unidades del mismo tipo
        """
        if not self.default_unit:
            return Unit.objects.none()
        
        unit_type = self.default_unit.unit_type
        
        # Para tipo "Unidad", solo permitir la misma unidad específica
        if unit_type.name == 'Unidad':
            return Unit.objects.filter(pk=self.default_unit.pk)
        
        # Para Peso y Volumen, permitir todas las unidades del mismo tipo
        return Unit.objects.filter(unit_type=unit_type)

    def clean(self):
        """Validar que la unidad esté definida"""
        if not self.default_unit:
            raise ValidationError('Debe especificar una unidad por defecto para este ingrediente.')

    class Meta:
        verbose_name = 'Ingrediente'
        verbose_name_plural = 'Ingredientes'
        ordering = ['name']
        # AGREGAR para evitar duplicados por usuario
        unique_together = [['user', 'name']]



class IngredientPrice(models.Model):
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE, related_name='prices')
    quantity = models.DecimalField(max_digits=10, decimal_places=3)
    unit = models.ForeignKey(Unit, on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    price_per_base_unit = models.DecimalField(max_digits=10, decimal_places=6, editable=False)
    purchase_date = models.DateField()
    supplier = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        """
        Calcular precio por unidad base.
        La unidad base es:
        - Para Peso: gramo (g)
        - Para Volumen: mililitro (ml)
        - Para Unidad: pieza (pz)
        
        conversion_to_base indica cuántas unidades base tiene 1 unidad de esta medida.
        """
        if self.quantity and self.price and self.unit:
            # Convertir la cantidad a unidades base
            quantity_in_base_units = Decimal(str(self.quantity)) * Decimal(str(self.unit.conversion_to_base))
            
            # Calcular precio por unidad base
            self.price_per_base_unit = Decimal(str(self.price)) / quantity_in_base_units
            
        super().save(*args, **kwargs)

    def clean(self):
        """Validar que la unidad sea compatible con el ingrediente"""
        if self.ingredient and self.unit:
            ingredient_unit_type = self.ingredient.get_unit_type()
            
            if not ingredient_unit_type:
                raise ValidationError('El ingrediente no tiene un tipo de unidad configurado.')
            
            if self.unit.unit_type != ingredient_unit_type:
                raise ValidationError(
                    f'Este ingrediente solo acepta unidades de tipo: {ingredient_unit_type.name}'
                )

    def get_display_price(self):
        """Retorna el precio formateado para mostrar"""
        unit_type_name = self.unit.unit_type.name
        
        if unit_type_name == 'Peso':
            # Mostrar precio por kg
            kg_unit = Unit.objects.filter(
                abbreviation='kg',
                unit_type__name='Peso'
            ).first()
            
            if kg_unit:
                price_per_kg = self.price_per_base_unit * Decimal(str(kg_unit.conversion_to_base))
                return f"${price_per_kg:.2f}/kg"
        
        elif unit_type_name == 'Volumen':
            # Mostrar precio por litro
            l_unit = Unit.objects.filter(
                abbreviation='L',
                unit_type__name='Volumen'
            ).first()
            
            if l_unit:
                price_per_l = self.price_per_base_unit * Decimal(str(l_unit.conversion_to_base))
                return f"${price_per_l:.2f}/L"
        
        elif unit_type_name == 'Unidad':
            # Mostrar precio por pieza
            price_per_pz = self.price_per_base_unit
            return f"${price_per_pz:.2f}/pz"
        
        # Fallback
        return f"${self.price:.2f}/{self.quantity}{self.unit.abbreviation}"

    def __str__(self):
        return f"{self.ingredient.name} - ${self.price} por {self.quantity} {self.unit.abbreviation}"

    def get_base_unit(self):
        """Retorna la unidad base del tipo"""
        return Unit.objects.filter(unit_type=self.unit.unit_type, is_base=True).first()
    
    class Meta:
        verbose_name = 'Precio de Ingrediente'
        verbose_name_plural = 'Precios de Ingredientes'
        ordering = ['-purchase_date']