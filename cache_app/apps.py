from django.apps import AppConfig


class CacheAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'cache_app'

    def ready(self):
        from .services.vector_index import create_index
        create_index()
