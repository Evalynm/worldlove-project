from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth import get_user_model

from donations.models import Donation

from .models import Profile

User = get_user_model()


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    extra = 0


class DonationHistoryInline(admin.TabularInline):
    model = Donation
    fk_name = "donor"
    extra = 0
    can_delete = False
    verbose_name = "donation record"
    verbose_name_plural = "donation history (read only)"
    fields = (
        "created_at",
        "campaign",
        "amount",
        "payment_method",
        "transaction_reference",
        "mpesa_receipt",
        "status",
    )
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


admin.site.unregister(User)


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    inlines = (ProfileInline, DonationHistoryInline)
