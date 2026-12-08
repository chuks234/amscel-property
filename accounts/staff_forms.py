from django import forms

from .models import StaffProfile, StaffBankDetails


class StaffPersonalForm(forms.ModelForm):

    class Meta:

        model = StaffProfile

        fields = [
            "first_name",
            "middle_name",
            "last_name",
            "email",
            "residential_address",
            "phone_number",
        ]

        labels = {
            "first_name": "First Name",
            "middle_name": "Middle Name (Optional)",
            "last_name": "Surname",
            "email": "Email Address",
            "residential_address": "Residential Address",
            "phone_number": "Phone Number",
        }

        widgets = {
            "residential_address": forms.Textarea(
                attrs={"rows": 3}
            ),

            "phone_number": forms.TextInput(
                attrs={"type": "tel"}
            ),
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        required_fields = [
            "first_name",
            "last_name",
            "email",
            "residential_address",
            "phone_number",
        ]

        for field in required_fields:

            if field in self.fields:
                self.fields[field].required = True


class StaffBankForm(forms.ModelForm):

    class Meta:

        model = StaffBankDetails

        fields = [
            "bank_name",
            "account_name",
            "account_number",
        ]

        labels = {
            "bank_name": "Bank Name",
            "account_name": "Account Holder's Name",
            "account_number": "Bank Account Number",
        }

        widgets = {
            "account_number": forms.TextInput(
                attrs={
                    "maxlength": "10",
                    "inputmode": "numeric",
                    "autocomplete": "off",
                }
            ),
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for field in self.fields.values():

            field.required = True

    def clean_account_number(self):

        number = self.cleaned_data[
            "account_number"
        ].strip()

        if (
            len(number) != 10
            or not number.isascii()
            or not number.isdigit()
        ):

            raise forms.ValidationError(
                "Enter a valid 10-digit bank account number."
            )

        return number