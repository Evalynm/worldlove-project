from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from core.admin_views import dashboard

urlpatterns = [
    path("staff/", dashboard, name="admin_dashboard"),
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("contact/", include("contact.urls")),
    path("volunteers/", include("volunteers.urls")),
    path("partners/", include("partners.urls")),
    path("donations/", include("donations.urls")),
    path("stories/", include("stories.urls")),
    path("", include("core.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
