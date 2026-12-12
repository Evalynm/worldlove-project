from django.urls import path

from . import views

urlpatterns = [
    path("csrf/", views.csrf_token, name="contact_csrf"),
    path("submit/", views.submit_enquiry, name="contact_submit"),
]
