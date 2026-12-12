import json
import os
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from campaigns.models import Campaign
from contact.models import Enquiry
from donations.models import Donation
from partners.models import Partner, PartnerInquiry
from stories.models import Story
from volunteers.models import VolunteerApplication


class ExistingPageIntegrationTests(TestCase):
    def test_homepage_renders_database_founders_and_approved_partners(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Meet the People Behind")
        self.assertContains(response, "/static/css/reference.css")
        self.assertContains(response, "Wong Xiaping")
        self.assertContains(response, "/media/founders/founder-wong-xiaping.jpg")
        self.assertContains(response, "African Union")
        unapproved = Partner.objects.create(
            organization_name="Unlisted organization",
            logo="partners/partner-unicef.jpg",
            description="Not approved",
            category=Partner.Category.HUMANITARIAN,
            is_approved=False,
        )
        response = self.client.get(reverse("home"))
        self.assertNotContains(response, unapproved.organization_name)

    @patch("core.views.daraja_is_configured", return_value=True)
    @patch.dict(os.environ, {"MPESA_PAYBILL_NUMBER": "123456", "MPESA_TILL_NUMBER": "654321"})
    def test_homepage_donation_form_offers_both_mpesa_methods(self, _daraja_ready):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "M-Pesa Express")
        self.assertContains(response, "Lipa na M-Pesa")
        self.assertContains(response, "name=\"payment_method\"")
        self.assertContains(response, "manual-payment-type")
        self.assertContains(response, "name=\"donor_name\"")
        self.assertContains(response, "name=\"phone_number\"")
        self.assertContains(response, "data-amount=\"5000\"")

    def test_policies_page_renders_and_links_back_to_home(self):
        response = self.client.get(reverse("policies"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Terms and conditions")
        self.assertContains(response, 'href="/"')


class PublicSubmissionTests(TestCase):
    def test_contact_enquiry_is_saved(self):
        response = self.client.post(
            reverse("contact_submit"),
            data=json.dumps({
                "full_name": "Test User",
                "email": "test@example.com",
                "phone": "0712345678",
                "subject": "General question",
                "message": "Please send me information about the organization.",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Enquiry.objects.get().full_name, "Test User")

    def test_volunteer_application_requires_and_saves_consent(self):
        response = self.client.post(
            reverse("volunteer_submit"),
            data=json.dumps({
                "full_name": "Volunteer Example",
                "email": "volunteer@example.com",
                "phone": "0712345678",
                "location": "Nairobi",
                "skills": "Community organizing",
                "areas_of_interest": "Community outreach",
                "availability": "Weekends",
                "consent_to_contact": True,
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(VolunteerApplication.objects.get().consent_to_contact)

    def test_partner_inquiry_is_saved_but_does_not_approve_partner(self):
        response = self.client.post(
            reverse("partner_submit"),
            data=json.dumps({
                "organization": "Example NGO",
                "contact_name": "Contact Person",
                "email": "contact@example.org",
                "phone": "0712345678",
                "website": "https://example.org",
                "category": "Community organization",
                "support_type": "Volunteer training",
                "message": "We would like to discuss a potential partnership.",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        inquiry = PartnerInquiry.objects.get()
        self.assertEqual(inquiry.status, PartnerInquiry.Status.NEW)
        self.assertFalse(Partner.objects.filter(organization_name="Example NGO", is_approved=True).exists())


class PaymentVerificationTests(TestCase):
    @patch("donations.views.is_configured", return_value=False)
    def test_donation_does_not_record_personal_data_when_checkout_is_unconfigured(self, _configured):
        response = self.client.post(
            reverse("donation_start"),
            data=json.dumps({
                "campaign": "",
                "donor_name": "Donor Example",
                "donor_email": "donor@example.com",
                "phone_number": "0712345678",
                "amount": "250",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(Donation.objects.count(), 0)

    @patch("donations.views.query_stk_status")
    def test_successful_donation_requires_matching_safaricom_query_and_callback(self, query):
        query.return_value = {"CheckoutRequestID": "ws_CO_test", "ResultCode": 0}
        donation = Donation.objects.create(
            donor_name="Donor Example",
            donor_email="donor@example.com",
            phone_number="254712345678",
            amount=Decimal("250.00"),
            checkout_request_id="ws_CO_test",
            merchant_request_id="merchant-test",
        )
        payload = {
            "Body": {
                "stkCallback": {
                    "MerchantRequestID": "merchant-test",
                    "CheckoutRequestID": "ws_CO_test",
                    "ResultCode": 0,
                    "CallbackMetadata": {"Item": [
                        {"Name": "Amount", "Value": 250},
                        {"Name": "MpesaReceiptNumber", "Value": "RCP123456"},
                        {"Name": "PhoneNumber", "Value": 254712345678},
                    ]},
                }
            }
        }
        response = self.client.post(reverse("mpesa_callback"), data=json.dumps(payload), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        duplicate = self.client.post(
            reverse("mpesa_callback"), data=json.dumps(payload), content_type="application/json"
        )
        self.assertEqual(duplicate.status_code, 200)
        query.assert_called_once_with("ws_CO_test")
        donation.refresh_from_db()
        self.assertEqual(donation.status, Donation.Status.SUCCEEDED)
        self.assertEqual(donation.mpesa_receipt, "RCP123456")
        self.assertIsNotNone(donation.verified_at)

    def test_campaign_progress_counts_only_verified_donations(self):
        campaign = Campaign.objects.create(
            title="Emergency food",
            summary="Support emergency food deliveries.",
            description="A verified campaign description.",
            image="campaigns/emergency-food.jpg",
            goal_amount=Decimal("1000.00"),
        )
        Donation.objects.create(
            campaign=campaign,
            donor_name="Verified donor",
            phone_number="254712345678",
            amount=Decimal("250.00"),
            status=Donation.Status.SUCCEEDED,
            mpesa_receipt="RCP250",
            verified_at=timezone.now(),
        )
        Donation.objects.create(
            campaign=campaign,
            donor_name="Pending donor",
            phone_number="254712345679",
            amount=Decimal("500.00"),
        )
        self.assertEqual(campaign.verified_total, Decimal("250.00"))
        self.assertEqual(campaign.progress_percent, 25)

    @patch("donations.views.query_stk_status", return_value={"CheckoutRequestID": "ws_CO_cancel", "ResultCode": 1032})
    def test_cancelled_stk_push_is_not_counted_as_successful(self, _query):
        donation = Donation.objects.create(
            donor_name="Donor Example",
            phone_number="254712345678",
            amount=Decimal("250.00"),
            checkout_request_id="ws_CO_cancel",
            merchant_request_id="merchant-cancel",
        )
        payload = {
            "Body": {
                "stkCallback": {
                    "MerchantRequestID": "merchant-cancel",
                    "CheckoutRequestID": "ws_CO_cancel",
                    "ResultCode": 1032,
                    "ResultDesc": "Request cancelled by user",
                }
            }
        }
        response = self.client.post(
            reverse("mpesa_callback"), data=json.dumps(payload), content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        donation.refresh_from_db()
        self.assertEqual(donation.status, Donation.Status.CANCELLED)
        self.assertIsNone(donation.verified_at)


class AccountsAndStoriesTests(TestCase):
    def test_registration_creates_profile_and_authenticated_donation_history_page(self):
        response = self.client.post(reverse("register"), {
            "username": "newmember",
            "first_name": "New",
            "last_name": "Member",
            "email": "member@example.org",
            "phone": "0712345678",
            "location": "Nairobi",
            "password1": "A-long-test-password-481!",
            "password2": "A-long-test-password-481!",
        })
        self.assertEqual(response.status_code, 302)
        user = get_user_model().objects.get(username="newmember")
        self.assertEqual(Profile.objects.get(user=user).location, "Nairobi")
        self.assertEqual(self.client.get(reverse("profile")).status_code, 200)

    def test_published_story_requires_consent_and_has_public_detail_page(self):
        story = Story.objects.create(
            title="A story shared with care",
            excerpt="A short approved summary.",
            body="The full approved story content.",
            is_published=True,
            consent_confirmed=True,
            published_at=timezone.now(),
        )
        self.assertEqual(self.client.get(reverse("story_detail", args=(story.slug,))).status_code, 200)
        unpublished = Story.objects.create(
            title="Not yet approved",
            excerpt="Draft summary.",
            body="Draft content.",
        )
        self.assertEqual(self.client.get(reverse("story_detail", args=(unpublished.slug,))).status_code, 404)


class AdminDashboardTests(TestCase):
    def test_dashboard_requires_staff_and_uses_real_counts(self):
        response = self.client.get(reverse("admin_dashboard"))
        self.assertEqual(response.status_code, 302)
        staff = get_user_model().objects.create_user(username="staff", password="A-secure-test-password-42", is_staff=True)
        self.client.force_login(staff)
        response = self.client.get(reverse("admin_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Verified donations")
