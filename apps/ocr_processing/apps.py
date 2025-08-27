from django.apps import AppConfig


class OcrProcessingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.ocr_processing'
    verbose_name = 'OCR Processing'
    
    def ready(self):
        import apps.ocr_processing.signals