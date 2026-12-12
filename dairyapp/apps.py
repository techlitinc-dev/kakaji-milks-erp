from django.apps import AppConfig
from django.db.models.signals import post_migrate


class DairyappConfig(AppConfig):
    name = 'dairyapp'

    def ready(self):
        from dairyapp.seed import create_erp_defaults

        post_migrate.connect(create_erp_defaults, sender=self)
