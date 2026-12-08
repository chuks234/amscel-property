from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminPasswordChangeForm
from django import forms
from .signals import STAFF_ROLES
from django.db import transaction
from django.db.models import Q
from django.core.exceptions import PermissionDenied

from .models import StaffProfile


User = get_user_model()


class StaffAdminPasswordChangeForm(
    AdminPasswordChangeForm
):

    @transaction.atomic
    def save(self, commit=True):

        user = super().save(commit=commit)

        if (
            commit
            and user.is_staff
            and not user.is_superuser
        ):

            profile, created = (
                StaffProfile.objects.get_or_create(
                    user=user
                )
            )

            profile.must_change_password = True

            profile.save(
                update_fields=[
                    "must_change_password"
                ]
            )

        return user


class AmscelUserAdmin(UserAdmin):

    change_password_form = (
        StaffAdminPasswordChangeForm
    )

    def get_form(self, request, obj=None, **kwargs):
        base = super().get_form(request, obj, **kwargs)
        class RoleForm(base):
            def clean(self):
                data = super().clean()
                staff = data.get('is_staff', self.instance.is_staff)
                superuser = data.get('is_superuser', self.instance.is_superuser)
                groups = data.get('groups')
                perms = data.get('user_permissions')
                if staff and not superuser and groups is not None:
                    names = list(groups.values_list('name', flat=True))
                    if len(names) != 1 or names[0] not in STAFF_ROLES or (perms is not None and perms.exists()):
                        raise forms.ValidationError('Assign exactly one staff department and no direct permissions.')
                return data
        return RoleForm

    def get_queryset(self, request):

        queryset = super().get_queryset(request)

        return queryset.exclude(
            Q(staff_profile__is_active=False)
            & Q(is_superuser=False)
        )

    def has_module_permission(self, request):

        return (
            request.user.is_active
            and request.user.is_superuser
        )

    def has_view_permission(self, request, obj=None):

        return self.has_module_permission(request)

    def has_add_permission(self, request):

        return self.has_module_permission(request)

    def has_change_permission(self, request, obj=None):

        if not self.has_module_permission(request):

            return False

        if obj and not obj.is_superuser:

            if StaffProfile.objects.filter(
                user=obj,
                is_active=False
            ).exists():

                return False

        return True

    def has_delete_permission(self, request, obj=None):

        user = request.user
        return (
            user.is_authenticated
            and user.is_active
            and user.is_staff
            and user.is_superuser
            and (obj is None or obj.pk != user.pk)
        )

    @transaction.atomic
    def delete_model(self, request, obj):

        if not self.has_delete_permission(request, obj):
            raise PermissionDenied("You cannot delete this account.")

        # Keep employee profiles and Django's protected relationships.
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):

        raise PermissionDenied("Bulk user deletion is disabled.")

    def save_model(self, request, obj, form, change):

        if change and not obj.is_superuser:

            if StaffProfile.objects.filter(
                user=obj,
                is_active=False
            ).exists():

                raise PermissionDenied(
                    "Deleted employee accounts "
                    "cannot be reactivated."
                )

        super().save_model(
            request, obj, form, change
        )

    def get_actions(self, request):

        actions = super().get_actions(request)

        actions.pop("delete_selected", None)

        return actions


if admin.site.is_registered(User):

    admin.site.unregister(User)


admin.site.register(
    User,
    AmscelUserAdmin
)