# Lazy import to avoid circular imports during application startup
from django.apps import apps
from django.utils.functional import SimpleLazyObject

class ProfileMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Get models only when needed - prevents import errors during WSGI load
        if request.user.is_authenticated:
            self._create_profiles_if_needed(request)

        response = self.get_response(request)
        return response

    def _create_profiles_if_needed(self, request):
        # Lazy load models to avoid circular imports
        Customer = apps.get_model('core', 'Customer')
        Courier = apps.get_model('core', 'Courier')

        if not hasattr(request.user, 'customer'):
            try:
                Customer.objects.get_or_create(user=request.user)
            except Exception:
                pass

        if not hasattr(request.user, 'courier'):
            try:
                Courier.objects.get_or_create(user=request.user)
            except Exception:
                pass
