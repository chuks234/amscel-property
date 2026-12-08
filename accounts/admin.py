from .executive import executive
from django.contrib import admin
from django.contrib.auth import get_user_model

from .models import (
    StaffProfile,
    CompanyReview,
    StaffBankDetails,
)

from .staff_deletion import delete_employees
from .hr_bank import HRBankDetailsInline
from .staff_forms import StaffPersonalForm, StaffBankForm


@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):

    form = StaffPersonalForm

    actions = [
        delete_employees,
    ]

    inlines = [
        HRBankDetailsInline,
    ]

    list_display = (
        "staff_id",
        "first_name",
        "last_name",
        "email",
        "phone_number",
        "department",
        "is_active",
        "user",
    )

    list_filter = (
        "department",
    )

    search_fields = (
        "staff_id",
        "first_name",
        "middle_name",
        "last_name",
        "email",
        "phone_number",
        "user__username",
    )

    def get_queryset(self, request):

        queryset = super().get_queryset(request)

        return queryset.filter(
            is_active=True
        )

    def is_hr(self, request):

        return (
            request.user.is_active
            and request.user.is_staff
            and request.user.groups.filter(
                name__in=["HR Officer", "General Manager"]
            ).exists()
        )

    def has_module_permission(self, request):

        return self.has_view_permission(request)

    def has_view_permission(self, request, obj=None):

        user = request.user

        return (
            user.is_authenticated
            and user.is_active
            and user.is_staff
            and (
                user.is_superuser
                or user.groups.filter(
                    name__in=["HR Officer", "General Manager", "Accountant"]
                ).exists()
            )
        )

    def has_add_permission(self, request):

        return (
            request.user.is_superuser
            or self.is_hr(request)
        )

    def has_change_permission(self, request, obj=None):

        return (
            request.user.is_superuser
            or self.is_hr(request)
        )

    def has_delete_permission(self, request, obj=None):

        return False

    def get_fields(self, request, obj=None):

        fields = [
            "staff_id",
            "first_name",
            "middle_name",
            "last_name",
            "email",
            "residential_address",
            "phone_number",
            "department",
            "is_active",
        ]

        if request.user.is_superuser:

            fields += [
                "user",
                "must_change_password",
                "profile_completed",
            ]

        return fields

    def get_readonly_fields(self, request, obj=None):

        fields = [
            "staff_id",
            "is_active",
        ]

        if obj and obj.user_id:

            fields.append("department")

            if request.user.is_superuser:

                fields.append("user")

        return fields

    def get_actions(self, request):

        actions = super().get_actions(request)

        actions.pop("delete_selected", None)

        if not request.user.is_superuser:

            actions.pop("delete_employees", None)

        return actions

    def formfield_for_foreignkey(
        self, db_field, request, **kwargs
    ):

        if db_field.name == "user":

            kwargs["queryset"] = (
                get_user_model().objects.filter(
                    is_active=True,
                    is_staff=True,
                    is_superuser=False,
                    staff_profile__isnull=True,
                )
            )

        return super().formfield_for_foreignkey(
            db_field, request, **kwargs
        )


@admin.register(CompanyReview)
class CompanyReviewAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "rating",
        "created_at",
    )

    list_filter = (
        "rating",
        "created_at",
    )

    search_fields = (
        "user__username",
        "comment",
    )

    def has_module_permission(self, request):

        return (
            request.user.is_superuser
            or (
                request.user.is_active
                and request.user.is_staff
                and request.user.groups.filter(
                    name__in=["Customer Care", "General Manager"]
                ).exists()
            )
        )

    def has_view_permission(self, request, obj=None):

        return self.has_module_permission(request)

    def has_add_permission(self, request):

        return executive(request.user)

    def has_change_permission(self, request, obj=None):

        return executive(request.user)

    def has_delete_permission(self, request, obj=None):

        return executive(request.user)


@admin.register(StaffBankDetails)
class StaffBankDetailsAdmin(admin.ModelAdmin):

    form = StaffBankForm

    list_display = (
        "employee_id",
        "staff",
        "department",
        "employment_active",
        "bank_name",
        "account_name",
        "masked_account_number",
        "is_verified",
    )

    search_fields = (
        "staff__staff_id",
        "staff__first_name",
        "staff__middle_name",
        "staff__last_name",
        "bank_name",
        "account_name",
    )

    list_filter = (
        "staff__department",
        "bank_name",
        "is_verified",
    )

    def get_queryset(self, request):

        queryset = super().get_queryset(request)

        return queryset.filter(
            staff__is_active=True
        ).select_related("staff")

    @admin.display(description="Employee ID")
    def employee_id(self, obj):

        return obj.staff.staff_id

    @admin.display(description="Department")
    def department(self, obj):

        return obj.staff.department

    @admin.display(
        description="Active Employee",
        boolean=True
    )
    def employment_active(self, obj):

        return obj.staff.is_active

    @admin.display(description="Account Number")
    def masked_account_number(self, obj):

        if not obj.account_number:

            return "-"

        return "******" + obj.account_number[-4:]

    def is_accountant(self, request):

        return (
            request.user.is_active
            and request.user.is_staff
            and request.user.groups.filter(
                name__in=["Accountant", "General Manager"]
            ).exists()
        )

    def has_module_permission(self, request):

        return (
            request.user.is_superuser
            or self.is_accountant(request)
        )

    def has_view_permission(self, request, obj=None):

        return (
            request.user.is_superuser
            or self.is_accountant(request)
        )

    def has_add_permission(self, request):

        return executive(request.user)

    def has_change_permission(self, request, obj=None):

        return executive(request.user)

    def has_delete_permission(self, request, obj=None):

        return False

    def get_fields(self, request, obj=None):

        if executive(request.user):

            return [
                "staff",
                "bank_name",
                "account_name",
                "account_number",
                "is_verified",
            ]

        return [
            "staff",
            "bank_name",
            "account_name",
            "masked_account_number",
            "is_verified",
        ]

    def get_readonly_fields(self, request, obj=None):

        if executive(request.user):

            if obj:

                return ["staff"]

            return []

        return self.get_fields(request, obj)

    def formfield_for_foreignkey(
        self, db_field, request, **kwargs
    ):

        if db_field.name == "staff":

            kwargs["queryset"] = (
                StaffProfile.objects.filter(
                    is_active=True
                )
            )

        return super().formfield_for_foreignkey(
            db_field, request, **kwargs
        )

    def save_model(self, request, obj, form, change):

        bank_fields = {
            "staff",
            "bank_name",
            "account_name",
            "account_number",
        }

        if not change or bank_fields.intersection(
            form.changed_data
        ):

            obj.is_verified = False

        super().save_model(
            request, obj, form, change
        )

    def get_actions(self, request):

        actions = super().get_actions(request)

        actions.pop("delete_selected", None)

        return actions


# Register monthly payroll administration.
from . import payroll_admin

# Register staff account security.
from . import staff_security
from .models import StaffAssessment
@admin.register(StaffAssessment)
class StaffAssessmentAdmin(admin.ModelAdmin):
    list_display = ('staff', 'date', 'rating', 'assessor')
    readonly_fields = ('assessor', 'created_at')

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "staff":
            kwargs["queryset"] = StaffProfile.objects.filter(is_active=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def has_module_permission(self, request):
        return request.user.is_active and request.user.is_staff and (request.user.is_superuser or request.user.groups.filter(name="General Manager").exists())

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_add_permission(self, request):
        return self.has_module_permission(request)

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    def save_model(self, request, obj, form, change):
        obj.assessor = request.user
        super().save_model(request, obj, form, change)
from . import sales_admin

from . import expense_admin
