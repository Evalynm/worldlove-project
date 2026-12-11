from django.contrib import admin

from .models import Campaign


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ("title", "goal_amount", "admin_verified_total", "is_featured", "is_active", "created_at")
    list_filter = ("is_active", "is_featured", "created_at")
    search_fields = ("title", "summary", "description")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")

    @admin.display(description="Verified donations")
    def admin_verified_total(self, obj):
        return obj.verified_total
