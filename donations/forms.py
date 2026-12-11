import re

from django import forms

from campaigns.models import Campaign

from .models import Donation


class DonationForm(forms.ModelForm):
    campaign = forms.ModelChoiceField(
        queryset=Campaign.objects.none(), required=False, empty_label="Where it is needed most"
    )

    class Meta:
        model = Donation
        fields = ("campaign", "donor_name", "donor_email", "phone_number", "amount")
        widgets = {
            "amount": forms.NumberInput(attrs={"min": "1", "step": "1", "inputmode": "numeric"}),
            "phone_number": forms.TextInput(attrs={"autocomplete": "tel", "placeholder": "+254 7XX XXX XXX"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["campaign"].queryset = Campaign.objects.filter(is_active=True)
        self.fields["amount"].min_value = 1

    def clean_phone_number(self):
        value = re.sub(r"[\s()-]", "", self.cleaned_data["phone_number"])
        if value.startswith("+"):
            value = value[1:]
        if value.startswith("0") and len(value) == 10:
            value = "254" + value[1:]
        if not re.fullmatch(r"254[17]\d{8}", value):
            raise forms.ValidationError("Enter a valid Kenyan M-Pesa number, such as 0712 345 678.")
        return value

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount % 1:
            raise forms.ValidationError("M-Pesa donations must be a whole number of Kenyan shillings.")
        if amount > 250000:
            raise forms.ValidationError("The per-transaction limit is KES 250,000.")
        return amount
