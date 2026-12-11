from django.shortcuts import render

from campaigns.models import Campaign
from donations.mpesa import is_configured as daraja_is_configured
from partners.models import Partner
from stories.models import Story

from .models import Founder


def home(request):
    context = {
        "founders": Founder.objects.filter(is_published=True),
        "partners": Partner.objects.filter(is_approved=True),
        "featured_campaigns": Campaign.objects.filter(is_active=True, is_featured=True),
        "active_campaigns": Campaign.objects.filter(is_active=True),
        "published_stories": Story.objects.filter(is_published=True).select_related("author"),
        "daraja_ready": daraja_is_configured(),
    }
    return render(request, "core/home.html", context)


def policies(request):
    return render(request, "core/policies.html")
