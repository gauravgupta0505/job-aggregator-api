from django.apps import AppConfig


class AppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'job_aggregator.app'

    def ready(self):
        # Import signals when the app is ready
        import job_aggregator.app.signals
