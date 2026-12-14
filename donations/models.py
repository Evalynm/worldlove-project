from decimal import Decimal
import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class DonorApplication(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        REVIEWING = "reviewing", "Reviewing"
        APPROVED = "approved", "Approved"
        DECLINED = "declined", "Declined"

    full_name = models.CharField(max_length=160)
    email = models.EmailField()
    phone_number = models.CharField(max_length=24)
    message = models.TextField(max_length=1000, blank=True)
    consent_to_contact = models.BooleanField(default=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SUBMITTED, db_index=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    admin_notes = models.TextField(blank=True)

    class Meta:
        ordering = ("-submitted_at",)

    def __str__(self):
        return f"{self.full_name} - {self.get_status_display()}"


class Donation(models.Model):
    class PaymentMethod(models.TextChoices):
        STK_PUSH = "stk_push", "M-Pesa Express"
        MANUAL_PAYBILL = "manual_paybill", "Manual Paybill"
        MANUAL_TILL = "manual_till", "Manual Till"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending payment"
        SUCCEEDED = "succeeded", "Verified successful"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    campaign = models.ForeignKey(
        "campaigns.Campaign", on_delete=models.PROTECT, related_name="donations", null=True, blank=True
    )
    donor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, related_name="donations", null=True, blank=True
    )
    donor_name = models.CharField(max_length=160)
    donor_email = models.EmailField(blank=True)
    phone_number = models.CharField(max_length=24)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("1.00"))])
    currency = models.CharField(max_length=3, default="KES", editable=False)
    payment_method = models.CharField(max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.STK_PUSH)
    transaction_reference = models.CharField(max_length=24, unique=True, null=True, blank=True)
    message = models.TextField(max_length=1000, blank=True)
    show_in_recent_donations = models.BooleanField(default=False)
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True)
    checkout_request_id = models.CharField(max_length=80, unique=True, null=True, blank=True)
    merchant_request_id = models.CharField(max_length=80, blank=True)
    mpesa_receipt = models.CharField(max_length=32, unique=True, null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, related_name="verified_donations", null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("status", "created_at"))]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gte=Decimal("1.00")), name="donation_amount_minimum"),
        ]

    def __str__(self):
        return f"KES {self.amount} · {self.donor_name} ({self.get_status_display()})"


class MpesaCallbackEvent(models.Model):
    class Outcome(models.TextChoices):
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"
        DEFERRED = "deferred", "Deferred for verification"

    donation = models.ForeignKey(
        Donation, on_delete=models.SET_NULL, related_name="callback_events", null=True, blank=True
    )
    checkout_request_id = models.CharField(max_length=80, blank=True, db_index=True)
    merchant_request_id = models.CharField(max_length=80, blank=True)
    callback_result_code = models.CharField(max_length=12, blank=True)
    outcome = models.CharField(max_length=12, choices=Outcome.choices, db_index=True)
    detail = models.CharField(max_length=255, blank=True)
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ("-received_at",)
        indexes = [models.Index(fields=("outcome", "received_at"))]

    def __str__(self):
        request_id = self.checkout_request_id or "Unknown request"
        return f"{request_id} - {self.get_outcome_display()}"
