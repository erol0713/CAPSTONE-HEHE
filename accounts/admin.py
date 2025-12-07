from django.contrib import admin
from .models import UserProfile

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'full_name', 'city', 'province', 'phone_number')
    readonly_fields = ('avatar_preview',)
    fields = ('user', 'role', 'full_name', 'address_line', 'city', 'province', 'postal_code', 'phone_number', 'avatar', 'avatar_preview')

    def avatar_preview(self, obj):
        if obj.avatar:
            return f'<img src="{obj.avatar.url}" style="height:64px;width:64px;object-fit:cover;border-radius:50%;">'
        return "—"
    avatar_preview.allow_tags = True
    avatar_preview.short_description = "Preview"
