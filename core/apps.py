from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _
# from django.conf import settings
class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'
    verbose_name = 'Core'

    def ready(self):
        import core.signals
