from django import forms

from .models import VolunteerApplication


class VolunteerApplicationForm(forms.ModelForm):
    consent_to_contact = forms.BooleanField(required=True)

    class Meta:
        model = VolunteerApplication
        fields = (
            "full_name",
            "email",
            "phone",
            "location",
            "skills",
            "areas_of_interest",
            "availability",
            "consent_to_contact",
        )
        widgets = {"skills": forms.Textarea(attrs={"rows": 3}), "areas_of_interest": forms.TextInput()}
