from django.conf import settings
from django.db import models
from staff.models import DogRecord


class AdoptionRequest(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("declined", "Declined"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="adoption_requests",
    )
    dog = models.ForeignKey(
        DogRecord,
        on_delete=models.CASCADE,
        related_name="adoption_requests",
    )
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "dog")
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"{self.user} -> {self.dog} ({self.status})"


class ReclaimRequest(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("declined", "Declined"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reclaim_requests",
    )
    dog = models.ForeignKey(
        DogRecord,
        on_delete=models.CASCADE,
        related_name="reclaim_requests",
    )
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "dog")
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"Reclaim {self.user} -> {self.dog} ({self.status})"
