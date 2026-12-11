from django.contrib import admin

from .models import Enquiry


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ("subject", "full_name", "email", "status", "submitted_at")
    list_filter = ("status", "submitted_at")
    search_fields = ("subject", "full_name", "email", "message")
    list_editable = ("status",)
    readonly_fields = ("submitted_at",)
