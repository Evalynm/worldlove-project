from django.contrib import admin
from django.contrib import messages
from django.db import transaction
from django.utils import timezone

from .models import Donation


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = (
        "created_at", "donor_name", "amount", "payment_method", "campaign", "status", "mpesa_receipt", "verified_at"
    )
    list_filter = ("status", "payment_method", "currency", "created_at")
    search_fields = (
        "donor_name", "donor_email", "phone_number", "transaction_reference", "mpesa_receipt", "checkout_request_id"
    )
    actions = ("verify_manual_payments", "reject_manual_payments")
    readonly_fields = (
        "campaign",
        "donor",
        "donor_name",
        "donor_email",
        "phone_number",
        "amount",
        "currency",
        "payment_method",
        "transaction_reference",
        "message",
        "show_in_recent_donations",
        "status",
        "checkout_request_id",
        "merchant_request_id",
        "mpesa_receipt",
        "verified_at",
        "verified_by",
        "public_id",
        "created_at",
        "updated_at",
    )
    date_hierarchy = "created_at"
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description="Verify selected manual M-Pesa payments")
    def verify_manual_payments(self, request, queryset):
        verified = 0
        with transaction.atomic():
            for donation in queryset.select_for_update():
                if (
                    donation.payment_method == Donation.PaymentMethod.STK_PUSH
                    or donation.status != Donation.Status.PENDING
                    or not donation.transaction_reference
                ):
                    continue
                donation.status = Donation.Status.SUCCEEDED
                donation.mpesa_receipt = donation.transaction_reference
                donation.verified_at = timezone.now()
                donation.verified_by = request.user
                donation.save(update_fields=("status", "mpesa_receipt", "verified_at", "verified_by", "updated_at"))
                verified += 1
        self.message_user(request, f"Verified {verified} manual payment(s).", messages.SUCCESS)

    @admin.action(description="Mark selected manual M-Pesa payments as failed")
    def reject_manual_payments(self, request, queryset):
        failed = queryset.filter(
            payment_method__in=(Donation.PaymentMethod.MANUAL_PAYBILL, Donation.PaymentMethod.MANUAL_TILL),
            status=Donation.Status.PENDING,
        ).update(status=Donation.Status.FAILED, updated_at=timezone.now())
        self.message_user(request, f"Marked {failed} manual payment(s) as failed.", messages.SUCCESS)
