from django.urls import path

from . import views

urlpatterns = [
    path("apply/", views.submit_donor_application, name="donor_application_submit"),
    path("start/", views.create_donation, name="donation_start"),
    path("mpesa/callback/", views.mpesa_callback, name="mpesa_callback"),
    path("<uuid:public_id>/", views.donation_receipt, name="donation_receipt"),
    path("<uuid:public_id>/status/", views.donation_status, name="donation_status"),
]
