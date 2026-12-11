from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_default_types(sender, instance, created, **kwargs):
    if created:
        from apps.projects.models import ProjectType

        ProjectType.create_defaults(instance)
