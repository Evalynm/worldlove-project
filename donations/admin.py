from django.contrib import admin

from .models import Donation


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = ("created_at", "donor_name", "amount", "campaign", "status", "mpesa_receipt", "verified_at")
    list_filter = ("status", "currency", "created_at")
    search_fields = ("donor_name", "donor_email", "phone_number", "mpesa_receipt", "checkout_request_id")
    readonly_fields = (
        "donor",
        "amount",
        "currency",
        "status",
        "checkout_request_id",
        "merchant_request_id",
        "mpesa_receipt",
        "verified_at",
        "created_at",
        "updated_at",
    )
    date_hierarchy = "created_at"
    actions = None

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
