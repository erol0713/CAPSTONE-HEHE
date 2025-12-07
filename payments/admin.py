from django.contrib import admin
from .models import Payment, Penalty, ViolationType

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('user', 'dog', 'amount', 'method', 'status', 'gateway', 'created_at')
    list_filter = ('status', 'method', 'gateway')

@admin.register(ViolationType)
class ViolationTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'amount', 'active', 'created_at')
    list_filter = ('active',)
    search_fields = ('name',)

@admin.register(Penalty)
class PenaltyAdmin(admin.ModelAdmin):
    list_display = ('user', 'dog', 'violation_type', 'reason', 'amount', 'paid', 'created_at')
    list_filter = ('paid', 'violation_type')
    search_fields = ('reason', 'user__username', 'dog__name')
