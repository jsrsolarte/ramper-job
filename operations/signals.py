from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import ApplicantActivity


@receiver(post_save, sender=get_user_model())
def initialize_applicant_activity(sender, instance, created, **kwargs):
    if created and not instance.is_staff and not instance.is_superuser:
        ApplicantActivity.objects.get_or_create(
            user=instance,
            defaults={"last_authenticated_activity": instance.last_login or instance.date_joined or timezone.now()},
        )


from .models import QualityOrigin, RefreshBatch


@receiver(post_save, sender=RefreshBatch)
def record_origin(sender, instance, created, raw=False, **kwargs):
    import os
    from django.conf import settings

    if created and not raw and settings.QUALITY_ENABLED and instance.origin == "automatic":
        QualityOrigin.objects.create(
            batch=instance, version=os.getenv("APP_VERSION", "")[:80],
            image=os.getenv("IMAGE_SHA", "")[:160],
        )
