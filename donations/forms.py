import re
import os

from django import forms

from campaigns.models import Campaign

from .models import Donation


class DonationForm(forms.ModelForm):
    donor_email = forms.EmailField(required=True)
    payment_method = forms.ChoiceField(choices=(), initial=Donation.PaymentMethod.STK_PUSH)
    transaction_reference = forms.CharField(required=False, max_length=24, strip=True)
    show_in_recent_donations = forms.BooleanField(required=False)

    campaign = forms.ModelChoiceField(
        queryset=Campaign.objects.none(), required=False, empty_label="Where it is needed most"
    )

    class Meta:
        model = Donation
        fields = (
            "campaign",
            "payment_method",
            "donor_name",
            "donor_email",
            "phone_number",
            "amount",
            "transaction_reference",
            "message",
            "show_in_recent_donations",
        )
        widgets = {
            "amount": forms.NumberInput(attrs={"min": "1", "step": "1", "inputmode": "numeric"}),
            "phone_number": forms.TextInput(attrs={"autocomplete": "tel", "placeholder": "+254 7XX XXX XXX"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["campaign"].queryset = Campaign.objects.filter(is_active=True)
        self.fields["amount"].min_value = 1
        self.fields["payment_method"].initial = Donation.PaymentMethod.STK_PUSH
        methods = [(Donation.PaymentMethod.STK_PUSH, "M-Pesa Express (STK Push)")]
        if os.getenv("MPESA_PAYBILL_NUMBER", "").strip():
            methods.append((Donation.PaymentMethod.MANUAL_PAYBILL, "Manual Paybill"))
        if os.getenv("MPESA_TILL_NUMBER", "").strip():
            methods.append((Donation.PaymentMethod.MANUAL_TILL, "Manual Till"))
        self.fields["payment_method"].choices = methods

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

    def clean_transaction_reference(self):
        value = self.cleaned_data.get("transaction_reference", "").strip().upper()
        if value and not re.fullmatch(r"[A-Z0-9]{6,24}", value):
            raise forms.ValidationError("Enter the M-Pesa transaction code shown in your confirmation message.")
        if value and Donation.objects.filter(transaction_reference=value).exists():
            raise forms.ValidationError("That M-Pesa transaction code has already been submitted.")
        return value

    def clean(self):
        cleaned = super().clean()
        method = cleaned.get("payment_method")
        if method in (Donation.PaymentMethod.MANUAL_PAYBILL, Donation.PaymentMethod.MANUAL_TILL):
            if not cleaned.get("transaction_reference"):
                self.add_error("transaction_reference", "Enter the M-Pesa transaction code after paying.")
        elif cleaned.get("transaction_reference"):
            self.add_error("transaction_reference", "A transaction code is only used for manual payments.")
        return cleaned
