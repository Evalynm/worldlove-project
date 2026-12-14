import csv

from django.contrib import admin
from django.contrib import messages
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone

from .models import Donation, DonorApplication, MpesaCallbackEvent


@admin.register(DonorApplication)
class DonorApplicationAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "phone_number", "status", "submitted_at", "reviewed_at")
    list_filter = ("status", "submitted_at")
    search_fields = ("full_name", "email", "phone_number")
    readonly_fields = ("submitted_at", "reviewed_at")
    actions = ("approve_applications", "decline_applications", "mark_reviewing")

    @admin.action(description="Approve selected donor applications", permissions=("change",))
    def approve_applications(self, request, queryset):
        updated = queryset.exclude(status=DonorApplication.Status.DECLINED).update(
            status=DonorApplication.Status.APPROVED, reviewed_at=timezone.now()
        )
        self.message_user(request, f"Approved {updated} donor application(s).", messages.SUCCESS)

    @admin.action(description="Decline selected donor applications", permissions=("change",))
    def decline_applications(self, request, queryset):
        updated = queryset.exclude(status=DonorApplication.Status.DECLINED).update(
            status=DonorApplication.Status.DECLINED, reviewed_at=timezone.now()
        )
        self.message_user(request, f"Declined {updated} donor application(s).", messages.SUCCESS)

    @admin.action(description="Mark selected applications as reviewing", permissions=("change",))
    def mark_reviewing(self, request, queryset):
        updated = queryset.exclude(status__in=(DonorApplication.Status.APPROVED, DonorApplication.Status.DECLINED)).update(
            status=DonorApplication.Status.REVIEWING, reviewed_at=timezone.now()
        )
        self.message_user(request, f"Marked {updated} donor application(s) as reviewing.", messages.SUCCESS)

    def save_model(self, request, obj, form, change):
        if change and "status" in form.changed_data:
            obj.reviewed_at = timezone.now()
        super().save_model(request, obj, form, change)


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = (
        "created_at", "donor_name", "amount", "payment_method", "campaign", "status", "mpesa_receipt", "verified_at"
    )
    list_filter = ("status", "payment_method", "currency", "created_at")
    search_fields = (
        "donor_name", "donor_email", "phone_number", "transaction_reference", "mpesa_receipt", "checkout_request_id"
    )
    actions = ("verify_manual_payments", "reject_manual_payments", "export_selected_csv")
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

    @admin.action(description="Export selected donations as CSV", permissions=("view",))
    def export_selected_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="world-love-donations.csv"'
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow(
            (
                "Donor name",
                "Donor email",
                "Phone number",
                "Amount",
                "Currency",
                "Payment method",
                "Transaction reference",
                "M-Pesa receipt",
                "Status",
                "Campaign",
                "Created at",
                "Verified at",
                "Verified by",
            )
        )

        def safe_cell(value):
            text = str(value or "")
            if text.startswith(("=", "+", "-", "@", "\t", "\r")):
                return f"'{text}"
            return text

        for donation in queryset.select_related("campaign", "verified_by").iterator():
            writer.writerow(
                safe_cell(value)
                for value in (
                    donation.donor_name,
                    donation.donor_email,
                    donation.phone_number,
                    donation.amount,
                    donation.currency,
                    donation.get_payment_method_display(),
                    donation.transaction_reference,
                    donation.mpesa_receipt,
                    donation.get_status_display(),
                    donation.campaign.title if donation.campaign_id else "",
                    donation.created_at.isoformat(),
                    donation.verified_at.isoformat() if donation.verified_at else "",
                    donation.verified_by.get_username() if donation.verified_by_id else "",
                )
            )
        return response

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


@admin.register(MpesaCallbackEvent)
class MpesaCallbackEventAdmin(admin.ModelAdmin):
    list_display = (
        "received_at",
        "checkout_request_id",
        "callback_result_code",
        "outcome",
        "donation",
        "detail",
    )
    list_filter = ("outcome", "received_at")
    search_fields = ("checkout_request_id", "merchant_request_id", "callback_result_code", "detail")
    date_hierarchy = "received_at"
    readonly_fields = tuple(field.name for field in MpesaCallbackEvent._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
