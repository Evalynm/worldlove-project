from django.contrib import admin
from django.utils import timezone

from .models import VolunteerApplication


@admin.register(VolunteerApplication)
class VolunteerApplicationAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "location", "status", "submitted_at")
    list_filter = ("status", "submitted_at")
    search_fields = ("full_name", "email", "phone", "location", "skills")
    list_editable = ("status",)
    readonly_fields = ("submitted_at", "reviewed_at")

    def save_model(self, request, obj, form, change):
        if change and "status" in form.changed_data:
            obj.reviewed_at = timezone.now()
        super().save_model(request, obj, form, change)
