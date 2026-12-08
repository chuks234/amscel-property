from .executive import executive
from datetime import datetime, time

from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render, redirect
from django.utils import timezone
from django.utils.cache import add_never_cache_headers

from .models import MonthlyPayroll


class PaymentConfirmationForm(forms.Form):

    payment_reference = forms.CharField(
        max_length=200,
        required=True,
        strip=True,
        label="Bank Payment Reference"
    )

    payment_date = forms.DateField(
        initial=timezone.localdate,
        label="Payment Date",
        widget=forms.DateInput(
            format="%Y-%m-%d",
            attrs={"type": "date"}
        )
    )

    confirmed = forms.BooleanField(
        required=True,
        label=(
            "I confirm that the bank has "
            "successfully paid this payroll."
        )
    )

    def clean_payment_date(self):

        date = self.cleaned_data["payment_date"]

        if date > timezone.localdate():

            raise forms.ValidationError(
                "Payment date cannot be in the future."
            )

        return date


@admin.action(description="Confirm salary payment")
def confirm_payroll_payment(
    modeladmin, request, queryset
):

    if (
        not request.user.is_authenticated
        or not request.user.is_active
        or not request.user.is_staff
        or not executive(request.user)
    ):

        raise PermissionDenied

    if request.method != "POST":

        raise PermissionDenied

    if queryset.count() != 1:

        messages.error(
            request,
            "Select exactly one payroll."
        )

        return

    payroll = queryset.first()

    if payroll.status != "approved":

        messages.error(
            request,
            "Only approved payroll can be marked as paid."
        )

        return

    if not payroll.entries.exists():

        messages.error(
            request,
            "This payroll contains no employee salaries."
        )

        return

    if "confirm_payment" in request.POST:

        form = PaymentConfirmationForm(request.POST)

        if form.is_valid():

            with transaction.atomic():

                payroll = (
                    MonthlyPayroll.objects
                    .select_for_update()
                    .get(pk=payroll.pk)
                )

                if payroll.status != "approved":

                    messages.error(
                        request,
                        "This payroll is no longer "
                        "awaiting payment."
                    )

                    return redirect(
                        "admin:accounts_monthlypayroll_changelist"
                    )

                reference = form.cleaned_data[
                    "payment_reference"
                ].strip()

                payment_date = form.cleaned_data[
                    "payment_date"
                ]

                if (
                    payroll.approved_at
                    and payment_date
                    < timezone.localdate(
                        payroll.approved_at
                    )
                ):

                    form.add_error(
                        "payment_date",
                        "Payment cannot precede "
                        "payroll approval."
                    )

                elif MonthlyPayroll.objects.filter(
                    payment_reference__iexact=reference,
                    status="paid"
                ).exclude(
                    pk=payroll.pk
                ).exists():

                    form.add_error(
                        "payment_reference",
                        "This payment reference "
                        "is already recorded."
                    )

                else:

                    payroll.payment_reference = reference

                    payroll.paid_at = timezone.make_aware(
                        datetime.combine(
                            payment_date,
                            time.min
                        )
                    )

                    payroll.status = "paid"

                    payroll.save(
                        update_fields=[
                            "payment_reference",
                            "paid_at",
                            "status",
                            "updated_at",
                        ]
                    )

                    modeladmin.log_change(
                        request,
                        payroll,
                        "Bank payment confirmed by "
                        "Administrator."
                    )

                    messages.success(
                        request,
                        f"{payroll} successfully "
                        "marked as paid."
                    )

                    return redirect(
                        "admin:accounts_monthlypayroll_changelist"
                    )

    else:

        form = PaymentConfirmationForm()

    context = {
        **modeladmin.admin_site.each_context(request),

        "title": "Confirm Payroll Payment",

        "payroll": payroll,

        "form": form,

        "total": sum(
            entry.net_salary
            for entry in payroll.entries.all()
        ),

        "opts": modeladmin.model._meta,
    }

    response = render(
        request,
        "admin/payroll_payment_confirmation.html",
        context
    )

    add_never_cache_headers(response)

    return response