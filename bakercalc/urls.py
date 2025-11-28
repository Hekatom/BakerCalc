from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Redirección raíz al dashboard
    path('', RedirectView.as_view(url='/dashboard/', permanent=False)),
    
    # Autenticación con allauth
    path('accounts/', include('allauth.urls')),
    
    # Perfil de usuario
    path('profile/', include('profiles.urls')),
    
    # Apps del proyecto
    path('dashboard/', include('core.urls')),
    path('ingredients/', include('ingredients.urls')),
    path('recipes/', include('recipes.urls')),
    path('costs/', include('costs.urls')),
]