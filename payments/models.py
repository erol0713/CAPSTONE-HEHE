from django.contrib.auth import get_user_model
from django.db import models

User = get_user_model()

class Payment(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("paid", "Paid"),
        ("failed", "Failed"),
    )

    METHOD_CHOICES = (
        ('gcash', 'GCash'),
        ('wallet', 'E-Wallet'),
        ('card', 'Card'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    dog = models.ForeignKey("staff.DogRecord", on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.DecimalField(max_digits=9, decimal_places=2)
    method = models.CharField(max_length=20, choices=METHOD_CHOICES)
    reference = models.CharField(max_length=100, blank=True)
    gateway = models.CharField(max_length=50, blank=True)
    gateway_session_id = models.CharField(max_length=150, blank=True)
    gateway_txn_id = models.CharField(max_length=150, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.user} - {self.amount} ({self.method})"


class ViolationType(models.Model):
    """Reusable violation/offense templates staff can attach to captured dogs."""

    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    amount = models.DecimalField(max_digits=9, decimal_places=2)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name",)

    def __str__(self) -> str:
        return f"{self.name} - {self.amount}"


class Penalty(models.Model):
    # Dog-focused penalty; user is optional to avoid blocking when the owner is unknown.
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    dog = models.ForeignKey(
        "staff.DogRecord",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="penalties",
    )
    violation_type = models.ForeignKey(
        ViolationType,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="penalties",
    )
    reason = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=9, decimal_places=2)
    paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        target = self.dog or self.user or "Unassigned"
        return f"Penalty for {target} ({'paid' if self.paid else 'unpaid'})"
