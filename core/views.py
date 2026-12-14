import os

from django.conf import settings
from django.db.models import Q, Sum
from django.shortcuts import render
from django.utils import timezone

from campaigns.models import Campaign
from donations.mpesa import is_configured as daraja_is_configured
from donations.models import Donation
from partners.models import Partner
from stories.models import Story

from .models import Founder


def home(request):
    now = timezone.now()
    active_campaigns = Campaign.objects.filter(is_active=True).filter(
        Q(starts_at__isnull=True) | Q(starts_at__lte=now),
        Q(ends_at__isnull=True) | Q(ends_at__gte=now),
    )
    context = {
        "founders": Founder.objects.filter(is_published=True),
        "partners": Partner.objects.filter(is_approved=True),
        "featured_campaigns": active_campaigns.filter(is_featured=True),
        "active_campaigns": active_campaigns.filter(is_featured=False),
        "published_stories": Story.objects.filter(is_published=True).select_related("author"),
        "daraja_ready": daraja_is_configured(),
        "message_delivery_configured": settings.MESSAGE_DELIVERY_CONFIGURED,
        "manual_paybill_number": os.getenv("MPESA_PAYBILL_NUMBER", "").strip(),
        "manual_till_number": os.getenv("MPESA_TILL_NUMBER", "").strip(),
        "manual_payment_reference": os.getenv("MPESA_ACCOUNT_REFERENCE", "WORLDLOVE").strip(),
        "verified_donation_total": Donation.objects.filter(status=Donation.Status.SUCCEEDED).aggregate(
            total=Sum("amount")
        )["total"] or 0,
        "verified_donation_count": Donation.objects.filter(status=Donation.Status.SUCCEEDED).count(),
        "recent_public_donations": Donation.objects.filter(
            status=Donation.Status.SUCCEEDED, show_in_recent_donations=True
        ).only("donor_name", "amount", "verified_at")[:5],
    }
    return render(request, "core/home.html", context)


def policies(request):
    manual_payment_available = bool(
        os.getenv("MPESA_PAYBILL_NUMBER", "").strip() or os.getenv("MPESA_TILL_NUMBER", "").strip()
    )
    return render(
        request,
        "core/policies.html",
        {
            "daraja_ready": daraja_is_configured(),
            "manual_payment_available": manual_payment_available,
        },
    )
