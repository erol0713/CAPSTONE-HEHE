from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

class UserProfile(models.Model):
    ROLE_CHOICES = (
        ('user', 'User'),
        ('staff', 'Staff'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user')
    full_name = models.CharField(max_length=150, blank=True)
    address_line = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    province = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    phone_number = models.CharField(max_length=30, blank=True)
    avatar = models.ImageField(upload_to="profiles/avatars/", blank=True, null=True)

    def __str__(self) -> str:
        return f"{self.user.username} ({self.role})"


@receiver(post_save, sender=User)
def ensure_profile_role(sender, instance, created, **kwargs):
    """
    Keep UserProfile in sync with staff/superuser status.
    Superusers/staff get role='staff'; others default to 'user'.
    """
    profile, _ = UserProfile.objects.get_or_create(user=instance)
    target_role = "staff" if instance.is_staff or instance.is_superuser else "user"
    if profile.role != target_role:
        profile.role = target_role
        profile.save(update_fields=["role"])
