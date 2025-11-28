from django.urls import path
from . import views

app_name = 'recipes'

urlpatterns = [
    # Recetas
    path('', views.recipe_list, name='recipe_list'),
    path('create/', views.recipe_create, name='recipe_create'),
    path('<int:pk>/', views.recipe_detail, name='recipe_detail'),
    path('<int:pk>/edit/', views.recipe_edit, name='recipe_edit'),
    path('<int:pk>/delete/', views.recipe_delete, name='recipe_delete'),
    
    # Ingredientes de receta
    path('<int:recipe_pk>/ingredients/add/', views.recipe_ingredient_add, name='recipe_ingredient_add'),
    path('ingredients/<int:pk>/edit/', views.recipe_ingredient_edit, name='recipe_ingredient_edit'),
    path('ingredients/<int:pk>/delete/', views.recipe_ingredient_delete, name='recipe_ingredient_delete'),
    
    # Producción
    path('<int:recipe_pk>/production/create/', views.production_log_create, name='production_log_create'),
    path('production/<int:pk>/', views.production_log_detail, name='production_log_detail'),  # NUEVO
    path('production/<int:pk>/edit/', views.production_log_edit, name='production_log_edit'),
    path('production/<int:pk>/delete/', views.production_log_delete, name='production_log_delete'),
    
    # Transporte en producción
    path('production/<int:pk>/transport/add/', views.production_log_add_transport, name='production_log_add_transport'),  # NUEVO
    path('production/<int:log_pk>/transport/<int:transport_pk>/delete/', views.production_log_delete_transport, name='production_log_delete_transport'),

    # Costos Variables en Producción
    path('production/<int:pk>/add-variable-cost/', views.production_log_add_variable_cost, name='production_log_add_variable_cost'),
    path('production/<int:log_pk>/delete-variable-cost/<int:variable_pk>/', views.production_log_delete_variable_cost, name='production_log_delete_variable_cost'),
]