from django.urls import path

from . import views

urlpatterns = [path("inquiries/", views.submit_inquiry, name="partner_submit")]
