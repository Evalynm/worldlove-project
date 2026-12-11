from django.urls import path

from . import views

urlpatterns = [path("submit/", views.submit_enquiry, name="contact_submit")]
