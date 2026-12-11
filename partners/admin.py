from django.contrib import admin

from .models import Partner, PartnerInquiry


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ("organization_name", "category", "is_approved", "display_order", "created_at")
    list_filter = ("is_approved", "category")
    search_fields = ("organization_name", "description")
    prepopulated_fields = {"slug": ("organization_name",)}
    list_editable = ("is_approved", "display_order")


@admin.register(PartnerInquiry)
class PartnerInquiryAdmin(admin.ModelAdmin):
    list_display = ("organization", "contact_name", "email", "status", "submitted_at")
    list_filter = ("status", "submitted_at")
    search_fields = ("organization", "contact_name", "email", "support_type")
    list_editable = ("status",)
    readonly_fields = ("submitted_at",)
