from datetime import date, datetime, time
from decimal import Decimal

from django.contrib.admin.models import LogEntry
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.db.models import Count, Q, Sum
from django.shortcuts import render
from django.utils import timezone
from django.db.models.functions import TruncMonth

from campaigns.models import Campaign
from contact.models import Enquiry
from donations.models import Donation, DonorApplication
from partners.models import Partner, PartnerInquiry
from stories.models import Story
from volunteers.models import VolunteerApplication


@staff_member_required
def dashboard(request):
    today = timezone.localdate()

    def month_start(offset):
        month_index = today.year * 12 + today.month - 1 + offset
        return date(month_index // 12, month_index % 12 + 1, 1)

    months = [month_start(offset) for offset in range(-5, 1)]
    start_at = timezone.make_aware(datetime.combine(months[0], time.min), timezone.get_current_timezone())
    end_at = timezone.make_aware(datetime.combine(month_start(1), time.min), timezone.get_current_timezone())
    monthly_records = (
        Donation.objects.filter(
            status=Donation.Status.SUCCEEDED,
            created_at__gte=start_at,
            created_at__lt=end_at,
        )
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Sum("amount"), donations=Count("pk"))
        .order_by("month")
    )
    monthly_by_key = {
        (record["month"].year, record["month"].month): record for record in monthly_records
    }
    chart_max = max((record["total"] for record in monthly_by_key.values()), default=Decimal("0.00"))
    monthly_fundraising = []
    for month in months:
        record = monthly_by_key.get((month.year, month.month), {})
        total = record.get("total") or Decimal("0.00")
        monthly_fundraising.append(
            {
                "label": month.strftime("%b"),
                "total": total,
                "donations": record.get("donations", 0),
                "height": round(float(total / chart_max * 100)) if chart_max else 0,
            }
        )

    User = get_user_model()
    donor_accounts = User.objects.filter(is_staff=False, is_superuser=False)
    pending_volunteers = VolunteerApplication.objects.filter(status=VolunteerApplication.Status.SUBMITTED).count()
    new_enquiries = Enquiry.objects.filter(status=Enquiry.Status.NEW).count()
    new_partner_inquiries = PartnerInquiry.objects.filter(status=PartnerInquiry.Status.NEW).count()
    pending_donations = Donation.objects.filter(status=Donation.Status.PENDING).count()
    pending_donor_applications = DonorApplication.objects.filter(
        status=DonorApplication.Status.SUBMITTED
    ).count()
    donation_total = Donation.objects.filter(status=Donation.Status.SUCCEEDED).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    active_campaign_count = Campaign.objects.filter(is_active=True).filter(
        Q(starts_at__isnull=True) | Q(starts_at__lte=timezone.now()),
        Q(ends_at__isnull=True) | Q(ends_at__gte=timezone.now()),
    ).count()

    context = {
        "today": today,
        "campaign_count": active_campaign_count,
        "donation_total": donation_total,
        "donation_count": Donation.objects.filter(status=Donation.Status.SUCCEEDED).count(),
        "registered_donors": donor_accounts.count(),
        "total_volunteers": VolunteerApplication.objects.filter(status=VolunteerApplication.Status.APPROVED).count(),
        "pending_volunteers": pending_volunteers,
        "mpesa_success_count": Donation.objects.filter(
            status=Donation.Status.SUCCEEDED, payment_method=Donation.PaymentMethod.STK_PUSH
        ).count(),
        "pending_donations": pending_donations,
        "pending_donor_applications": pending_donor_applications,
        "failed_donations": Donation.objects.filter(status=Donation.Status.FAILED).count(),
        "new_volunteers": pending_volunteers,
        "new_enquiries": new_enquiries,
        "new_partner_inquiries": new_partner_inquiries,
        "approved_partners": Partner.objects.filter(is_approved=True).count(),
        "published_stories": Story.objects.filter(is_published=True).count(),
        "monthly_fundraising": monthly_fundraising,
        "recent_donations": Donation.objects.select_related("campaign").order_by("-created_at")[:6],
        "recent_registrations": donor_accounts.order_by("-date_joined")[:6],
        "recent_activities": LogEntry.objects.select_related("user", "content_type").order_by("-action_time")[:8],
        "notification_count": pending_volunteers + pending_donor_applications + pending_donations + new_enquiries + new_partner_inquiries,
    }
    return render(request, "admin/dashboard.html", context)
