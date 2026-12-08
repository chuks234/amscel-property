from .executive import executive
from .payroll_recovery import recover_approved
from django.contrib import admin
from django import forms
from django.db import transaction
from django.core.exceptions import PermissionDenied
from django.contrib.admin.utils import unquote

from .models import (
    MonthlyPayroll,
    PayrollEntry,
    PayrollRecommendation,
    StaffProfile,
)

from .payroll_actions import (
    submit_payroll,
    approve_payroll,
    return_to_draft,
)

from .payroll_exports import export_payroll_excel

from .payroll_payments import confirm_payroll_payment


def can_manage_payroll(request):

    user = request.user

    return (
        user.is_authenticated
        and user.is_active
        and user.is_staff
        and (
            executive(user)
            or user.groups.filter(
                name="Accountant"
            ).exists()
        )
    )


class PayrollEntryForm(forms.ModelForm):

    class Meta:

        model = PayrollEntry

        fields = [
            "staff",
            "salary",
            "allowance",
            "deduction",
            "remarks",
        ]

    def clean(self):

        data = super().clean()

        salary = data.get("salary")
        allowance = data.get("allowance")
        deduction = data.get("deduction")

        if None not in (
            salary,
            allowance,
            deduction,
        ):

            if (
                salary < 0
                or allowance < 0
                or deduction < 0
            ):

                raise forms.ValidationError(
                    "Salary amounts cannot be negative."
                )

            if deduction > salary + allowance:

                raise forms.ValidationError(
                    "Deduction cannot exceed total earnings."
                )

        return data


class PayrollEntryInline(admin.TabularInline):

    model = PayrollEntry

    form = PayrollEntryForm

    extra = 0

    def missing_staff_ids(self, obj=None):
        staff = StaffProfile.objects.filter(is_active=True)
        if obj and obj.pk:
            staff = staff.exclude(pk__in=obj.entries.values_list("staff_id", flat=True))
        return list(staff.order_by("first_name", "last_name", "pk").values_list("pk", flat=True))

    def get_extra(self, request, obj=None, **kwargs):
        if obj and obj.status != "draft":
            return 0
        return len(self.missing_staff_ids(obj))

    def get_formset(self, request, obj=None, **kwargs):
        base = super().get_formset(request, obj, **kwargs)
        if not can_manage_payroll(request) or (obj and obj.status != "draft"):
            return base

        missing = self.missing_staff_ids(obj)

        class PrefilledPayrollFormSet(base):
            def __init__(self, *args, **kwargs):
                kwargs.setdefault("initial", [{"staff": pk} for pk in missing])
                super().__init__(*args, **kwargs)

            def _construct_form(self, i, **kwargs):
                form = super()._construct_form(i, **kwargs)
                if self.initial_form_count() <= i < self.initial_form_count() + len(missing):
                    form.empty_permitted = False
                return form

        return PrefilledPayrollFormSet

    can_delete = True

    fields = (
        "staff",
        "salary",
        "allowance",
        "deduction",
        "net_salary",
        "remarks",
    )

    readonly_fields = (
        "net_salary",
    )

    def has_view_permission(self, request, obj=None):

        return can_manage_payroll(request)

    def has_add_permission(self, request, obj=None):

        return (
            can_manage_payroll(request)
            and (request.user.is_superuser or not executive(request.user))
            and (
                obj is None
                or obj.status == "draft"
            )
        )

    def has_change_permission(self, request, obj=None):

        return (
            can_manage_payroll(request)
            and (request.user.is_superuser or not executive(request.user))
            and (
                obj is None
                or obj.status == "draft"
            )
        )

    def has_delete_permission(self, request, obj=None):

        return (
            can_manage_payroll(request)
            and (request.user.is_superuser or not executive(request.user))
            and obj is not None
            and obj.status == "draft"
        )

    def formfield_for_foreignkey(
        self, db_field, request, **kwargs
    ):

        if db_field.name == "staff":

            kwargs["queryset"] = (
                StaffProfile.objects.filter(
                    is_active=True
                ).order_by(
                    "first_name",
                    "last_name"
                )
            )

        return super().formfield_for_foreignkey(
            db_field, request, **kwargs
        )


@admin.register(MonthlyPayroll)
class MonthlyPayrollAdmin(admin.ModelAdmin):

    actions = [
        submit_payroll,
        approve_payroll,
        return_to_draft,
        export_payroll_excel,
        confirm_payroll_payment,
    ]

    list_display = (
        "year",
        "month",
        "status",
        "employee_count",
        "total_payroll",
        "created_by",
        "approved_by",
        "paid_at",
        "payment_reference",
    )

    list_filter = (
        "year",
        "month",
        "status",
    )

    search_fields = (
        "created_by__username",
        "payment_reference",
    )

    ordering = (
        "-year",
        "-month",
    )

    fields = (
        "year",
        "month",
        "status",
        "created_by",
        "approved_by",
        "approved_at",
        "paid_at",
        "payment_reference",
    )

    inlines = [
        PayrollEntryInline,
    ]

    def get_actions(self, request):

        actions = super().get_actions(request)

        if not can_manage_payroll(request):

            return {}

        actions.pop("delete_selected", None)

        actions.pop("export_payroll_csv", None)

        actions["submit_payroll"] = (
            submit_payroll,
            "submit_payroll",
            "Submit payroll for approval",
        )

        actions["export_payroll_excel"] = (
            export_payroll_excel,
            "export_payroll_excel",
            "Download bank payment list (Excel)",
        )

        if executive(request.user) and not request.user.is_superuser:
            actions.pop("submit_payroll", None)
        if executive(request.user):

            actions["approve_payroll"] = (
                approve_payroll,
                "approve_payroll",
                "Approve submitted payroll",
            )

            actions["return_to_draft"] = (
                return_to_draft,
                "return_to_draft",
                "Return submitted payroll to draft",
            )

            actions["confirm_payroll_payment"] = (
                confirm_payroll_payment,
                "confirm_payroll_payment",
                "Confirm salary payment",
            )

        else:

            actions.pop(
                "approve_payroll", None
            )

            actions.pop(
                "return_to_draft", None
            )

            actions.pop(
                "confirm_payroll_payment", None
            )

        if request.user.is_superuser:
            actions["recover_approved"] = (recover_approved, "recover_approved", "Recover approved unpaid payroll to draft")
        return actions

    @admin.display(
        description="Number of Employees"
    )
    def employee_count(self, obj):

        return obj.entries.count()

    @admin.display(
        description="Total Net Payroll"
    )
    def total_payroll(self, obj):

        return sum(
            entry.net_salary
            for entry in obj.entries.all()
        )

    def has_module_permission(self, request):

        return can_manage_payroll(request)

    def has_view_permission(self, request, obj=None):

        return can_manage_payroll(request)

    def has_add_permission(self, request):

        return can_manage_payroll(request) and (request.user.is_superuser or not executive(request.user))

    def has_change_permission(self, request, obj=None):

        return (
            can_manage_payroll(request)
            and (request.user.is_superuser or not executive(request.user))
            and (
                obj is None
                or obj.status == "draft"
            )
        )

    def has_delete_permission(self, request, obj=None):
        user = request.user
        return (
            user.is_authenticated
            and user.is_active
            and user.is_staff
            and user.is_superuser
        )

    def get_deleted_objects(self, objs, request):
        # The normal collector blocks deletion because these two
        # payroll-owned relations deliberately use PROTECT.
        # Show them explicitly on the confirmation page instead.
        deleted = []
        counts = {"Monthly payrolls": 0, "Payroll entries": 0,
                  "Payroll recommendations": 0}
        protected = []
        for obj in objs:
            if not self.has_delete_permission(request, obj):
                protected.append(str(obj))
                continue
            entries = list(obj.entries.select_related("staff"))
            recommendations = list(PayrollRecommendation.objects.filter(payroll=obj))
            deleted.extend([
                str(obj),
                [f"Salary entry: {entry.staff}" for entry in entries]
                + [f"Manager recommendation #{item.pk}" for item in recommendations],
            ])
            counts["Monthly payrolls"] += 1
            counts["Payroll entries"] += len(entries)
            counts["Payroll recommendations"] += len(recommendations)
        return deleted, counts, set(), protected

    @transaction.atomic
    def delete_view(self, request, object_id, extra_context=None):
        if request.method == "POST":
            if not self.has_delete_permission(request):
                raise PermissionDenied
            payroll = MonthlyPayroll.objects.select_for_update().filter(
                pk=unquote(object_id)
            ).first()
            if payroll is not None and not self.has_delete_permission(request, payroll):
                raise PermissionDenied("Only the CEO can delete payrolls.")
        return super().delete_view(request, object_id, extra_context)

    @transaction.atomic
    def delete_model(self, request, obj):
        payroll = MonthlyPayroll.objects.select_for_update().get(pk=obj.pk)
        if not self.has_delete_permission(request, payroll):
            raise PermissionDenied("Only the CEO can delete payrolls.")
        PayrollRecommendation.objects.filter(payroll=payroll).delete()
        payroll.entries.all().delete()
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        # Bulk deletion remains disabled, including direct calls.
        raise PermissionDenied("Open each payroll to delete it individually.")

    def get_readonly_fields(self, request, obj=None):

        fields = [
            "status",
            "created_by",
            "approved_by",
            "approved_at",
            "paid_at",
            "payment_reference",
        ]

        if obj:

            fields += [
                "year",
                "month",
            ]

        return fields

    def save_model(self, request, obj, form, change):

        if not change:

            obj.created_by = request.user

        super().save_model(
            request, obj, form, change
        )

    @transaction.atomic
    def changeform_view(
        self,
        request,
        object_id=None,
        form_url="",
        extra_context=None,
    ):

        if request.method == "POST" and object_id:

            if not can_manage_payroll(request):

                raise PermissionDenied

            payroll = (
                MonthlyPayroll.objects
                .select_for_update()
                .filter(
                    pk=unquote(object_id)
                )
                .first()
            )

            if payroll and payroll.status != "draft":

                raise PermissionDenied(
                    "Submitted, approved or paid "
                    "payroll cannot be edited."
                )

        return super().changeform_view(
            request,
            object_id,
            form_url,
            extra_context,
        )