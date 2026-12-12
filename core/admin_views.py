from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum
from django.shortcuts import render

from campaigns.models import Campaign
from contact.models import Enquiry
from donations.models import Donation
from partners.models import Partner, PartnerInquiry
from stories.models import Story
from volunteers.models import VolunteerApplication


@staff_member_required
def dashboard(request):
    context = {
        "campaign_count": Campaign.objects.filter(is_active=True).count(),
        "donation_total": Donation.objects.filter(status=Donation.Status.SUCCEEDED).aggregate(total=Sum("amount"))["total"] or 0,
        "donation_count": Donation.objects.filter(status=Donation.Status.SUCCEEDED).count(),
        "pending_donations": Donation.objects.filter(status=Donation.Status.PENDING).count(),
        "failed_donations": Donation.objects.filter(status=Donation.Status.FAILED).count(),
        "new_volunteers": VolunteerApplication.objects.filter(status=VolunteerApplication.Status.SUBMITTED).count(),
        "new_enquiries": Enquiry.objects.filter(status=Enquiry.Status.NEW).count(),
        "new_partner_inquiries": PartnerInquiry.objects.filter(status=PartnerInquiry.Status.NEW).count(),
        "approved_partners": Partner.objects.filter(is_approved=True).count(),
        "published_stories": Story.objects.filter(is_published=True).count(),
    }
    return render(request, "admin/dashboard.html", context)
