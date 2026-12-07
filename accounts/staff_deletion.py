from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render

from .models import (
    StaffProfile,
    PayrollEntry,
    MonthlyPayroll,
    StaffBankDetails,
)


@admin.action(description="Delete selected employees")
def delete_employees(modeladmin, request, queryset):

    if (
        not request.user.is_active
        or not request.user.is_staff
        or not request.user.is_superuser
    ):

        raise PermissionDenied

    if request.method != "POST":

        raise PermissionDenied

    queryset = queryset.filter(
        is_active=True
    )

    if request.POST.get("confirm_deletion") != "yes":

        context = {
            **modeladmin.admin_site.each_context(request),

            "title": "Confirm Employee Deletion",

            "employees": queryset,

            "opts": modeladmin.model._meta,
        }

        return render(
            request,
            "admin/staff_delete_confirmation.html",
            context
        )

    deleted_count = 0

    staff_ids = list(
        queryset.values_list(
            "pk", flat=True
        )
    )

    for staff_id in staff_ids:

        with transaction.atomic():

            payrolls = list(
                MonthlyPayroll.objects
                .select_for_update()
                .filter(
                    entries__staff_id=staff_id
                )
                .order_by("pk")
            )

            staff = (
                StaffProfile.objects
                .select_for_update()
                .get(pk=staff_id)
            )

            if not staff.is_active:

                continue

            if staff.user_id:

                user = staff.user

                if (
                    user.is_superuser
                    or user.pk == request.user.pk
                ):

                    messages.error(
                        request,
                        "Administrator accounts "
                        "cannot be deleted."
                    )

                    continue

                user.is_active = False
                user.is_staff = False

                user.set_unusable_password()

                user.save()

                user.groups.clear()
                user.user_permissions.clear()

            for payroll in payrolls:

                if payroll.status == "submitted":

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

                    messages.warning(
                        request,
                        f"{payroll} returned to draft "
                        "following employee removal."
                    )

                elif payroll.status == "approved":

                    messages.warning(
                        request,
                        f"{payroll} contains a removed "
                        "employee. Review the bank "
                        "payment status before proceeding."
                    )

            PayrollEntry.objects.filter(
                staff=staff,
                payroll__status="draft"
            ).delete()

            StaffBankDetails.objects.filter(
                staff=staff
            ).update(
                is_verified=False
            )

            staff.is_active = False

            staff.save(
                update_fields=[
                    "is_active",
                    "updated_at",
                ]
            )

            modeladmin.log_change(
                request,
                staff,
                "Employee deleted from active system. "
                "Login and permissions revoked."
            )

            deleted_count += 1

    messages.success(
        request,
        f"{deleted_count} employee(s) deleted "
        "from the active system."
    )