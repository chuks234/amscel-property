from django import forms
from django.contrib import admin

from .models import StaffBankDetails


class HRBankDetailsForm(forms.ModelForm):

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

    def save(self, commit=True):

        bank = super().save(commit=False)

        if self.has_changed():

            bank.is_verified = False

        if commit:

            bank.save()

        return bank


class HRBankDetailsInline(admin.StackedInline):

    model = StaffBankDetails

    form = HRBankDetailsForm

    extra = 1
    max_num = 1
    can_delete = False

    verbose_name = "Employee Bank Details"
    verbose_name_plural = "Employee Bank Details"

    fields = (
        "bank_name",
        "account_name",
        "account_number",
        "is_verified",
    )

    readonly_fields = (
        "is_verified",
    )

    def can_manage(self, request, obj=None):

        user = request.user

        if not user.is_active or not user.is_staff:
            return False

        if user.is_superuser:
            return True

        if not user.groups.filter(
            name="HR Officer"
        ).exists():
            return False

        if obj is None:
            return True

        if not obj.is_active or obj.user_id:
            return False

        return not StaffBankDetails.objects.filter(
            staff=obj,
            is_verified=True,
        ).exists()

    def has_view_permission(self, request, obj=None):

        return self.can_manage(request, obj)

    def has_add_permission(self, request, obj=None):

        return self.can_manage(request, obj)

    def has_change_permission(self, request, obj=None):

        return self.can_manage(request, obj)

    def has_delete_permission(self, request, obj=None):

        return False