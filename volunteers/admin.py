from django.contrib import admin
from django.contrib import messages
from django.utils.html import format_html
from django.utils import timezone

from .models import VolunteerApplication


@admin.register(VolunteerApplication)
class VolunteerApplicationAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email_link", "phone_link", "location", "status", "submitted_at")
    list_filter = ("status", "submitted_at")
    search_fields = ("full_name", "email", "phone", "location", "skills")
    readonly_fields = ("submitted_at", "reviewed_at")
    actions = ("mark_reviewing", "approve_applications", "reject_applications")

    @admin.display(description="Email", ordering="email")
    def email_link(self, obj):
        return format_html('<a href="mailto:{}">{}</a>', obj.email, obj.email)

    @admin.display(description="Phone", ordering="phone")
    def phone_link(self, obj):
        return format_html('<a href="tel:{}">{}</a>', obj.phone, obj.phone)

    @admin.action(description="Mark selected applicants as reviewing", permissions=("change",))
    def mark_reviewing(self, request, queryset):
        updated = queryset.exclude(
            status__in=(VolunteerApplication.Status.APPROVED, VolunteerApplication.Status.DECLINED)
        ).update(status=VolunteerApplication.Status.REVIEWING, reviewed_at=timezone.now())
        self.message_user(request, f"Marked {updated} volunteer application(s) as reviewing.", messages.SUCCESS)

    @admin.action(description="Approve selected applicants", permissions=("change",))
    def approve_applications(self, request, queryset):
        eligible = queryset.exclude(status=VolunteerApplication.Status.DECLINED).filter(consent_to_contact=True)
        approved = eligible.update(status=VolunteerApplication.Status.APPROVED, reviewed_at=timezone.now())
        skipped = queryset.count() - approved
        self.message_user(request, f"Approved {approved} volunteer application(s).", messages.SUCCESS)
        if skipped:
            self.message_user(
                request,
                f"Skipped {skipped} application(s) without consent or already declined.",
                messages.WARNING,
            )

    @admin.action(description="Reject selected applicants", permissions=("change",))
    def reject_applications(self, request, queryset):
        declined = queryset.exclude(status=VolunteerApplication.Status.DECLINED).update(
            status=VolunteerApplication.Status.DECLINED,
            reviewed_at=timezone.now(),
        )
        self.message_user(request, f"Rejected {declined} volunteer application(s).", messages.SUCCESS)

    def save_model(self, request, obj, form, change):
        if change and "status" in form.changed_data:
            obj.reviewed_at = timezone.now()
        super().save_model(request, obj, form, change)
