from django.contrib import admin

from .models import Founder


@admin.register(Founder)
class FounderAdmin(admin.ModelAdmin):
    list_display = ("name", "position", "country", "is_published", "display_order")
    list_filter = ("is_published", "country")
    search_fields = ("name", "position", "country")
    list_editable = ("is_published", "display_order")
