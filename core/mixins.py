from django.contrib.auth.decorators import login_required
from functools import wraps


def user_required(view_func):
    """
    Decorador que requiere autenticación y pasa el usuario a la vista.
    Úsalo en todas las vistas que necesiten filtrar por usuario.
    """
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        return view_func(request, *args, **kwargs)
    return wrapper


def get_user_queryset(model, user):
    """
    Retorna un queryset filtrado por usuario para el modelo dado.
    """
    if hasattr(model, 'user'):
        return model.objects.filter(user=user)
    return model.objects.all()


def create_with_user(model, user, **kwargs):
    """
    Crea una instancia del modelo con el usuario automáticamente.
    """
    if hasattr(model, 'user'):
        kwargs['user'] = user
    return model.objects.create(**kwargs)