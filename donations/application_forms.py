import re

from django import forms

from .models import DonorApplication


class DonorApplicationForm(forms.ModelForm):
    consent_to_contact = forms.BooleanField(required=True)

    class Meta:
        model = DonorApplication
        fields = ("full_name", "email", "phone_number", "message", "consent_to_contact")

    def clean_phone_number(self):
        value = re.sub(r"[\s()-]", "", self.cleaned_data["phone_number"])
        if value.startswith("+"):
            value = value[1:]
        if value.startswith("0") and len(value) == 10:
            value = "254" + value[1:]
        if not re.fullmatch(r"254[17]\d{8}", value):
            raise forms.ValidationError("Enter a valid Kenyan phone number, such as 0712 345 678.")
        return value

