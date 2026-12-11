from django.urls import path

from . import views

urlpatterns = [
    path("start/", views.create_donation, name="donation_start"),
    path("mpesa/callback/", views.mpesa_callback, name="mpesa_callback"),
]
