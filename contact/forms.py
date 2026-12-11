from django import forms

from .models import Enquiry


class ContactForm(forms.ModelForm):
    message = forms.CharField(min_length=10, max_length=3000, widget=forms.Textarea(attrs={"rows": 5, "maxlength": 3000}))

    class Meta:
        model = Enquiry
        fields = ("full_name", "email", "phone", "subject", "message")
        widgets = {
            "subject": forms.Select(choices=(
                ("", "Choose a topic"),
                ("General question", "General question"),
                ("Volunteering", "Volunteering"),
                ("Partnership", "Partnership"),
                ("Donation", "Donation"),
                ("Other", "Other"),
            )),
        }
