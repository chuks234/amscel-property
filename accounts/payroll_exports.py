import csv

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import HttpResponse
from django.utils.cache import add_never_cache_headers

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from .payroll_actions import (
    validate_payroll,
    can_manage_payroll,
)


HEADERS = [
    "Staff ID",
    "Employee Name",
    "Bank Name",
    "Account Name",
    "Account Number",
    "Net Salary",
]


def safe_text(value):

    value = str(value or "")

    if value.lstrip().startswith(
        ("=", "+", "-", "@")
    ) or value.startswith(
        ("\t", "\r", "\n")
    ):

        return "'" + value

    return value


def get_payroll(modeladmin, request, queryset):

    if (
        not can_manage_payroll(request)
        or not modeladmin.has_view_permission(request)
    ):

        raise PermissionDenied

    if request.method != "POST":

        raise PermissionDenied

    if queryset.count() != 1:

        messages.error(
            request,
            "Select exactly one monthly payroll."
        )

        return None

    payroll = (
        queryset.select_for_update().first()
    )

    if payroll is None:

        messages.error(
            request,
            "The selected payroll was not found."
        )

        return None

    if payroll.status != "approved":

        messages.error(
            request,
            "Only approved payrolls can be exported."
        )

        return None

    if not payroll.approved_by_id or not payroll.approved_at:

        messages.error(
            request,
            "Payroll approval information is incomplete."
        )

        return None

    error = validate_payroll(
        payroll,
        check_snapshot=True
    )

    if error:

        messages.error(
            request,
            error
        )

        return None

    entries = list(
        payroll.entries.select_related(
            "staff"
        ).order_by(
            "staff__staff_id"
        )
    )

    if not entries:

        messages.error(
            request,
            "Payroll contains no employee salaries."
        )

        return None

    return payroll, entries


def payment_row(entry):

    return [
        entry.staff.staff_id,
        entry.employee_name,
        entry.bank_name,
        entry.account_name,
        entry.account_number,
        entry.net_salary,
    ]


@admin.action(
    description="Download bank payment list (CSV)"
)
@transaction.atomic
def export_payroll_csv(
    modeladmin, request, queryset
):

    result = get_payroll(
        modeladmin,
        request,
        queryset
    )

    if result is None:

        return

    payroll, entries = result

    filename = (
        f"AMSCEL_Payroll_"
        f"{payroll.year}_{payroll.month:02d}.csv"
    )

    response = HttpResponse(
        content_type="text/csv; charset=utf-8"
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{filename}"'
    )

    response["Cache-Control"] = "no-store, private"

    response["X-Content-Type-Options"] = "nosniff"

    add_never_cache_headers(response)

    response.write("\ufeff")

    writer = csv.writer(response)

    writer.writerow(HEADERS)

    for entry in entries:

        row = payment_row(entry)

        writer.writerow(
            [
                safe_text(value)
                for value in row[:5]
            ]
            + [
                format(row[5], ".2f")
            ]
        )

    modeladmin.log_change(
        request,
        payroll,
        "Approved payroll exported as CSV."
    )

    return response


@admin.action(
    description="Download bank payment list (Excel)"
)
@transaction.atomic
def export_payroll_excel(
    modeladmin, request, queryset
):

    result = get_payroll(
        modeladmin,
        request,
        queryset
    )

    if result is None:

        return

    payroll, entries = result

    workbook = Workbook()

    sheet = workbook.active

    sheet.title = "Bank Payment List"

    sheet.append(HEADERS)

    for cell in sheet[1]:

        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="10233F"
        )

    for entry in entries:

        row = payment_row(entry)

        row_number = sheet.max_row + 1

        for column, value in enumerate(
            row[:5],
            start=1
        ):

            cell = sheet.cell(
                row=row_number,
                column=column
            )

            cell.value = str(value or "")

            cell.data_type = "s"

            cell.number_format = "@"

        salary_cell = sheet.cell(
            row=row_number,
            column=6
        )

        salary_cell.value = row[5]

        salary_cell.number_format = "#,##0.00"

    widths = {
        "A": 24,
        "B": 35,
        "C": 25,
        "D": 35,
        "E": 22,
        "F": 20,
    }

    for column, width in widths.items():

        sheet.column_dimensions[
            column
        ].width = width

    sheet.freeze_panes = "A2"

    sheet.auto_filter.ref = sheet.dimensions

    filename = (
        f"AMSCEL_Payroll_"
        f"{payroll.year}_{payroll.month:02d}.xlsx"
    )

    response = HttpResponse(
        content_type=(
            "application/vnd.openxmlformats-"
            "officedocument.spreadsheetml.sheet"
        )
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{filename}"'
    )

    response["Cache-Control"] = "no-store, private"

    response["X-Content-Type-Options"] = "nosniff"

    add_never_cache_headers(response)

    workbook.save(response)

    workbook.close()

    modeladmin.log_change(
        request,
        payroll,
        "Approved payroll exported as Excel."
    )

    return response