from datetime import timedelta

from django.db import models
from django.utils import timezone
from payments.models import ViolationType


def default_adoptable_date():
    """Default adoptable date based on a 3-day holding rule."""
    return timezone.now().date() + timedelta(days=3)


class DogRecord(models.Model):
    STATUS_CHOICES = [
        ("available", "Available"),
        ("reclaim", "Reclaim (owner priority)"),
        ("adopted", "Adopted"),
        ("reclaimed", "Reclaimed"),
    ]

    name = models.CharField(max_length=150)
    age = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="available")
    breed = models.CharField(max_length=150, blank=True)
    photo = models.ImageField(upload_to="dogs/photos/", blank=True, null=True)
    adoptable_from = models.DateField(default=default_adoptable_date)
    penalty_violation = models.ForeignKey(
        ViolationType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="dog_records",
    )
    penalty_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return self.name

    @property
    def on_hold(self) -> bool:
        """True when the 3-day rule still applies (date in future)."""
        return bool(self.adoptable_from and self.adoptable_from > timezone.now().date())

    @property
    def age_display(self) -> str:
        """Human-friendly age assuming value stored in months."""
        if self.age is None:
            return "Unknown"
        if self.age < 12:
            months = self.age
            suffix = "month" if months == 1 else "months"
            return f"{months} {suffix}"
        years, months = divmod(self.age, 12)
        parts = []
        parts.append(f"{years} year{'s' if years != 1 else ''}")
        if months:
            parts.append(f"{months} month{'s' if months != 1 else ''}")
        return " ".join(parts)


class CaptureRecord(models.Model):
    dog = models.ForeignKey(
        DogRecord,
        on_delete=models.CASCADE,
        related_name="captures",
    )
    captured_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    photo = models.ImageField(upload_to="dogs/captures/", blank=True, null=True)

    class Meta:
        ordering = ("-captured_at",)

    def __str__(self) -> str:
        return f"Capture of {self.dog} on {self.captured_at.date()}"
