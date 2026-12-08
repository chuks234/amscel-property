from django.contrib import admin, messages
from django.db import transaction
from django.utils import timezone

from .models import (
    MonthlyPayroll,
    StaffProfile,
    StaffBankDetails,
)


def can_manage_payroll(request):

    user = request.user

    return (
        user.is_active
        and user.is_staff
        and (
            user.is_superuser
            or user.groups.filter(
                name="Accountant"
            ).exists()
        )
    )


def validate_payroll(payroll, check_snapshot=False):

    entries = list(
        payroll.entries.select_for_update()
    )

    active_staff = set(
        StaffProfile.objects.filter(
            is_active=True
        ).values_list("id", flat=True)
    )

    payroll_staff = {
        entry.staff_id for entry in entries
    }

    missing_ids = active_staff - payroll_staff
    inactive_ids = payroll_staff - active_staff

    def employee_labels(ids):
        return ", ".join(
            f"{staff} ({staff.staff_id or staff.pk})"
            for staff in StaffProfile.objects.filter(pk__in=ids).order_by(
                "first_name", "last_name", "pk"
            )
        )

    problems = []
    if missing_ids:
        problems.append("Missing active employees: " + employee_labels(missing_ids))
    if inactive_ids:
        problems.append("Remove inactive employees: " + employee_labels(inactive_ids))
    if problems:
        return " | ".join(problems) + ". Open the draft payroll and correct the employee list."
    if not entries:
        return "No employees have been added."

    for entry in entries:

        staff = entry.staff

        if not staff.first_name or not staff.last_name:

            return f"{staff.staff_id}: Incomplete employee name."

        if (
            entry.salary < 0
            or entry.allowance < 0
            or entry.deduction < 0
            or entry.net_salary < 0
        ):

            return f"{staff}: Invalid salary amount."

        bank = (
            StaffBankDetails.objects
            .select_for_update()
            .filter(staff=staff)
            .first()
        )

        if not bank or not bank.is_verified:

            return f"{staff}: Bank details are not verified."

        if (
            not bank.bank_name.strip()
            or not bank.account_name.strip()
            or len(bank.account_number) != 10
            or not bank.account_number.isascii()
            or not bank.account_number.isdigit()
        ):

            return f"{staff}: Invalid bank details."

        if check_snapshot:

            if (
                entry.employee_name != str(staff)
                or entry.bank_name != bank.bank_name
                or entry.account_name != bank.account_name
                or entry.account_number != bank.account_number
            ):

                return (
                    f"{staff}: Employee or bank details "
                    "have changed. Return payroll to draft."
                )

    return None


@admin.action(
    description="Submit payroll for approval"
)
def submit_payroll(modeladmin, request, queryset):

    if not can_manage_payroll(request):

        return

    for payroll_id in queryset.values_list(
        "pk", flat=True
    ):

        with transaction.atomic():

            payroll = (
                MonthlyPayroll.objects
                .select_for_update()
                .get(pk=payroll_id)
            )

            if payroll.status != "draft":

                modeladmin.message_user(
                    request,
                    f"{payroll}: Only drafts can be submitted.",
                    messages.ERROR,
                )

                continue

            error = validate_payroll(payroll)

            if error:

                modeladmin.message_user(
                    request,
                    error,
                    messages.ERROR,
                )

                continue

            for entry in payroll.entries.all():

                bank = StaffBankDetails.objects.get(
                    staff=entry.staff
                )

                entry.employee_name = str(entry.staff)
                entry.bank_name = bank.bank_name
                entry.account_name = bank.account_name
                entry.account_number = bank.account_number

                entry.save(
                    update_fields=[
                        "employee_name",
                        "bank_name",
                        "account_name",
                        "account_number",
                    ]
                )

            payroll.status = "submitted"

            payroll.save(
                update_fields=[
                    "status",
                    "updated_at",
                ]
            )

            modeladmin.log_change(
                request,
                payroll,
                "Payroll submitted for approval."
            )

            modeladmin.message_user(
                request,
                f"{payroll} submitted successfully.",
                messages.SUCCESS,
            )


@admin.action(
    description="Approve submitted payroll"
)
def approve_payroll(modeladmin, request, queryset):

    if not request.user.is_superuser:

        return

    for payroll_id in queryset.values_list(
        "pk", flat=True
    ):

        with transaction.atomic():

            payroll = (
                MonthlyPayroll.objects
                .select_for_update()
                .get(pk=payroll_id)
            )

            if payroll.status != "submitted":

                modeladmin.message_user(
                    request,
                    f"{payroll}: Payroll must be submitted first.",
                    messages.ERROR,
                )

                continue

            if payroll.created_by_id == request.user.pk:

                modeladmin.message_user(
                    request,
                    "You cannot approve payroll you created.",
                    messages.ERROR,
                )

                continue

            error = validate_payroll(
                payroll,
                check_snapshot=True
            )

            if error:

                modeladmin.message_user(
                    request,
                    error,
                    messages.ERROR,
                )

                continue

            from .management_views import fingerprint
            from .models import PayrollRecommendation
            if StaffProfile.objects.filter(is_active=True, user__is_active=True, user__is_staff=True, user__groups__name="General Manager").exists() and not PayrollRecommendation.objects.filter(payroll=payroll, fingerprint=fingerprint(payroll)).exists():
                modeladmin.message_user(request, "Manager recommendation required for this payroll version.", messages.ERROR)
                continue
            payroll.status = "approved"
            payroll.approved_by = request.user
            payroll.approved_at = timezone.now()

            payroll.save(
                update_fields=[
                    "status",
                    "approved_by",
                    "approved_at",
                    "updated_at",
                ]
            )

            modeladmin.log_change(
                request,
                payroll,
                "Payroll approved."
            )

            modeladmin.message_user(
                request,
                f"{payroll} approved successfully.",
                messages.SUCCESS,
            )


@admin.action(
    description="Return submitted payroll to draft"
)
def return_to_draft(modeladmin, request, queryset):

    if not request.user.is_superuser:

        return

    for payroll_id in queryset.values_list(
        "pk", flat=True
    ):

        with transaction.atomic():

            payroll = (
                MonthlyPayroll.objects
                .select_for_update()
                .get(pk=payroll_id)
            )

            if payroll.status != "submitted":

                modeladmin.message_user(
                    request,
                    "Only submitted payroll can "
                    "be returned to draft.",
                    messages.ERROR,
                )

                continue

            payroll.status = "draft"
            payroll.approved_by = None
            payroll.approved_at = None

            payroll.save(
                update_fields=[
                    "status",
                    "approved_by",
                    "approved_at",
                    "updated_at",
                ]
            )

            modeladmin.log_change(
                request,
                payroll,
                "Payroll returned to draft."
            )

            modeladmin.message_user(
                request,
                f"{payroll} returned to draft.",
                messages.SUCCESS,
            )