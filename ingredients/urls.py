from django.urls import path
from . import views

app_name = 'ingredients'

urlpatterns = [
    # Ingredientes
    path('', views.ingredient_list, name='ingredient_list'),
    path('create/', views.ingredient_create, name='ingredient_create'),
    path('<int:pk>/', views.ingredient_detail, name='ingredient_detail'),
    path('<int:pk>/edit/', views.ingredient_edit, name='ingredient_edit'),
    path('<int:pk>/delete/', views.ingredient_delete, name='ingredient_delete'),
    
    # Unidades
    path('units/', views.unit_list, name='unit_list'),
    path('units/create/', views.unit_create, name='unit_create'),
    path('units/<int:pk>/edit/', views.unit_edit, name='unit_edit'),
    path('units/<int:pk>/delete/', views.unit_delete, name='unit_delete'),
    
    # Precios
    path('prices/', views.price_list, name='price_list'),
    path('prices/create/', views.price_create, name='price_create'),
    path('prices/<int:pk>/edit/', views.price_edit, name='price_edit'),
    path('prices/<int:pk>/delete/', views.price_delete, name='price_delete'),
    path('prices/<int:pk>/set-active/', views.price_set_active, name='price_set_active'),
]