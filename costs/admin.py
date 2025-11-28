from django.contrib import admin
from .models import (
    TransportConfig, TransportCost, FixedCostType, 
    FixedCost, RecipeFixedCostAllocation,
    ProductionVariableCost, VariableCostItem
)

@admin.register(TransportConfig)
class TransportConfigAdmin(admin.ModelAdmin):
    list_display = ['vehicle_name', 'fuel_efficiency', 'fuel_price_per_liter', 'is_active']
    list_filter = ['is_active']

@admin.register(TransportCost)
class TransportCostAdmin(admin.ModelAdmin):
    list_display = ['production_log', 'transport_config', 'distance_km', 'calculated_cost', 'trip_date']
    list_filter = ['trip_date']
    date_hierarchy = 'trip_date'

@admin.register(FixedCostType)
class FixedCostTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']
    search_fields = ['name']

@admin.register(FixedCost)
class FixedCostAdmin(admin.ModelAdmin):
    list_display = ['fixed_cost_type', 'amount', 'month', 'payment_date']
    list_filter = ['fixed_cost_type', 'month']
    date_hierarchy = 'month'

@admin.register(RecipeFixedCostAllocation)
class RecipeFixedCostAllocationAdmin(admin.ModelAdmin):
    list_display = ['recipe', 'month', 'total_recipes_made', 'allocated_fixed_cost']
    list_filter = ['month']
    date_hierarchy = 'month'

@admin.register(VariableCostItem)
class VariableCostItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'unit_price', 'unit_name', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    list_editable = ['is_active']


@admin.register(ProductionVariableCost)
class ProductionVariableCostAdmin(admin.ModelAdmin):
    list_display = ['production_log', 'variable_cost_item', 'quantity', 'unit_price_at_use', 'calculated_cost', 'created_at']
    list_filter = ['created_at', 'variable_cost_item']
    search_fields = ['production_log__recipe__name', 'variable_cost_item__name', 'notes']
    readonly_fields = ['calculated_cost']