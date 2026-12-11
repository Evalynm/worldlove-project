from django.urls import path

from . import views

urlpatterns = [path("apply/", views.submit_application, name="volunteer_submit")]
