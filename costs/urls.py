from django.urls import path
from . import views

app_name = 'costs'

urlpatterns = [
    # Transporte
    path('transport/', views.transport_config_list, name='transport_config_list'),
    path('transport/create/', views.transport_config_create, name='transport_config_create'),
    path('transport/<int:pk>/edit/', views.transport_config_edit, name='transport_config_edit'),
    path('transport/<int:pk>/delete/', views.transport_config_delete, name='transport_config_delete'),
    path('transport-cost/create/', views.transport_cost_create, name='transport_cost_create'),
    
    # Tipos de Costos Fijos
    path('fixed-types/', views.fixed_cost_type_list, name='fixed_cost_type_list'),
    path('fixed-types/create/', views.fixed_cost_type_create, name='fixed_cost_type_create'),
    path('fixed-types/<int:pk>/edit/', views.fixed_cost_type_edit, name='fixed_cost_type_edit'),
    path('fixed-types/<int:pk>/delete/', views.fixed_cost_type_delete, name='fixed_cost_type_delete'),
    
    # Costos Fijos
    path('fixed/', views.fixed_cost_list, name='fixed_cost_list'),
    path('fixed/create/', views.fixed_cost_create, name='fixed_cost_create'),
    path('fixed/<int:pk>/edit/', views.fixed_cost_edit, name='fixed_cost_edit'),
    path('fixed/<int:pk>/delete/', views.fixed_cost_delete, name='fixed_cost_delete'),
    
    # Costos Variables
    path('variable-items/', views.variable_cost_item_list, name='variable_cost_item_list'),
    path('variable-items/create/', views.variable_cost_item_create, name='variable_cost_item_create'),
    path('variable-items/<int:pk>/edit/', views.variable_cost_item_edit, name='variable_cost_item_edit'),
    path('variable-items/<int:pk>/delete/', views.variable_cost_item_delete, name='variable_cost_item_delete'),
]