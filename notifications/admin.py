from django.contrib import admin

from .models import NotificationSetting


@admin.register(NotificationSetting)
class NotificationSettingAdmin(admin.ModelAdmin):

    list_display = (
        "__str__",
        "management_email",
        "management_enabled",
        "customer_acknowledgements",
        "updated_at",
    )

    readonly_fields = (
        "updated_at",
    )

    fieldsets = (

        (
            "Management Notifications",
            {
                "fields": (
                    "management_email",
                    "management_enabled",
                )
            }
        ),

        (
            "Customer Care Department",
            {
                "fields": (
                    "customer_care_email",
                    "customer_care_enabled",
                )
            }
        ),

        (
            "Human Resources Department",
            {
                "fields": (
                    "hr_email",
                    "hr_enabled",
                )
            }
        ),

        (
            "Accounts Department",
            {
                "fields": (
                    "accounts_email",
                    "accounts_enabled",
                )
            }
        ),

        (
            "Customer Acknowledgements",
            {
                "fields": (
                    "customer_acknowledgements",
                )
            }
        ),

        (
            "Website Notification Categories",
            {
                "fields": (
                    "contact_notifications",
                    "inspection_notifications",
                    "investment_notifications",
                    "career_notifications",
                    "review_notifications",
                )
            }
        ),

        (
            "System Information",
            {
                "fields": (
                    "updated_at",
                )
            }
        ),

    )

    def is_administrator(self, request):

        return (
            request.user.is_authenticated
            and request.user.is_active
            and request.user.is_staff
            and request.user.is_superuser
        )

    def has_module_permission(self, request):

        return self.is_administrator(request)

    def has_view_permission(self, request, obj=None):

        return self.is_administrator(request)

    def has_add_permission(self, request):

        return (
            self.is_administrator(request)
            and not NotificationSetting.objects.exists()
        )

    def has_change_permission(self, request, obj=None):

        return self.is_administrator(request)

    def has_delete_permission(self, request, obj=None):

        return False