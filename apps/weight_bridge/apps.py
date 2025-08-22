from django.apps import AppConfig


class WeightBridgeConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.weight_bridge'
    verbose_name = 'Weight Bridge'
    
    def ready(self):
        """Import signals when the app is ready."""
        import apps.weight_bridge.signals 