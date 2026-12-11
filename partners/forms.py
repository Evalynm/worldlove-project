from django import forms

from .models import PartnerInquiry


class PartnerInquiryForm(forms.ModelForm):
    message = forms.CharField(min_length=10, max_length=3000, widget=forms.Textarea(attrs={"rows": 4, "maxlength": 3000}))

    class Meta:
        model = PartnerInquiry
        fields = ("organization", "contact_name", "email", "phone", "website", "category", "support_type", "message")
        widgets = {"message": forms.Textarea(attrs={"rows": 4, "maxlength": 3000})}
