import json
import os
from decimal import Decimal
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.messages.storage.fallback import FallbackStorage
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from .admin import DonationAdmin
from .models import Donation


class ManualDonationTests(TestCase):
    @patch.dict(os.environ, {"MPESA_PAYBILL_NUMBER": "", "MPESA_TILL_NUMBER": "123456"})
    def test_manual_till_submission_stays_pending_until_staff_verifies(self):
        response = self.client.post(
            reverse("donation_start"),
            data=json.dumps({
                "payment_method": "manual_till",
                "donor_name": "Donor Example",
                "donor_email": "donor@example.com",
                "phone_number": "0712345678",
                "amount": "500",
                "transaction_reference": "QAB12CDEF3",
                "message": "For the food campaign.",
            }),
            content_type="application/json",
        )
        donation = Donation.objects.get()
        self.assertEqual(response.status_code, 202)
        self.assertEqual(donation.status, Donation.Status.PENDING)
        self.assertEqual(donation.payment_method, Donation.PaymentMethod.MANUAL_TILL)
        self.assertIsNone(donation.verified_at)
        self.assertEqual(donation.message, "For the food campaign.")

    def test_staff_manual_verification_records_audit_and_receipt(self):
        staff = get_user_model().objects.create_user(username="payment-reviewer", is_staff=True)
        donation = Donation.objects.create(
            donor_name="Donor Example",
            phone_number="254712345678",
            amount=Decimal("500.00"),
            payment_method=Donation.PaymentMethod.MANUAL_PAYBILL,
            transaction_reference="QAB12CDEF3",
        )
        request = RequestFactory().post("/admin/donations/donation/")
        request.user = staff
        request.session = {}
        request._messages = FallbackStorage(request)

        DonationAdmin(Donation, admin.site).verify_manual_payments(request, Donation.objects.filter(pk=donation.pk))

        donation.refresh_from_db()
        self.assertEqual(donation.status, Donation.Status.SUCCEEDED)
        self.assertEqual(donation.mpesa_receipt, "QAB12CDEF3")
        self.assertEqual(donation.verified_by, staff)
        self.assertIsNotNone(donation.verified_at)

    def test_pending_receipt_page_does_not_show_a_confirmed_receipt(self):
        donation = Donation.objects.create(
            donor_name="Donor Example",
            phone_number="254712345678",
            amount=Decimal("500.00"),
            payment_method=Donation.PaymentMethod.MANUAL_PAYBILL,
            transaction_reference="QAB12CDEF3",
        )
        response = self.client.get(reverse("donation_receipt", args=(donation.public_id,)))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "awaiting staff verification")
        self.assertNotContains(response, "PAYMENT CONFIRMED")
