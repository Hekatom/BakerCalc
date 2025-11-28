from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm

@login_required
def profile(request):
    """Vista del perfil del usuario"""
    user = request.user
    
    # Estadísticas del usuario (opcional)
    from ingredients.models import Ingredient
    from recipes.models import Recipe, RecipeProductionLog
    
    user_stats = {
        'total_ingredients': Ingredient.objects.filter(user=user).count(),
        'total_recipes': Recipe.objects.filter(user=user).count(),
        'total_productions': RecipeProductionLog.objects.filter(recipe__user=user).count(),
    }
    
    context = {
        'user': user,
        'stats': user_stats,
    }
    
    return render(request, 'profiles/profile.html', context)


@login_required
def change_password(request):
    """Vista para cambiar contraseña"""
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            # Importante: actualizar la sesión para que no se cierre después del cambio
            update_session_auth_hash(request, user)
            messages.success(request, 'Tu contraseña ha sido actualizada exitosamente.')
            return redirect('profiles:profile')
        else:
            messages.error(request, 'Por favor corrige los errores en el formulario.')
    else:
        form = PasswordChangeForm(request.user)
    
    context = {
        'form': form,
    }
    
    return render(request, 'profiles/change_password.html', context)