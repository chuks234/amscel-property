from .executive import executive
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminPasswordChangeForm, UserCreationForm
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


class ManagerCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email", "groups")

class AmscelUserAdmin(UserAdmin):

    change_password_form = (
        StaffAdminPasswordChangeForm
    )

    def managed_target(self, request, obj):
        return obj is None or (obj.pk != request.user.pk and obj.is_staff and not obj.is_superuser and not obj.groups.filter(name="General Manager").exists() and not obj.user_permissions.exists())

    @transaction.atomic
    def user_change_password(self, request, id, form_url=''):
        if not request.user.is_superuser:
            target = User.objects.select_for_update().filter(pk=id).first()
            if target is None or not self.has_change_permission(request,target):
                raise PermissionDenied
        return super().user_change_password(request,id,form_url)

    def get_fieldsets(self, request, obj=None):
        if request.user.is_superuser:
            return super().get_fieldsets(request,obj)
        if obj is None:
            return ((None, {"fields": ("username", "password1", "password2", "first_name", "last_name", "email", "groups")}),)
        return ((None, {"fields": ("username", "first_name", "last_name", "email", "groups")}),)

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if db_field.name == "groups" and not request.user.is_superuser:
            kwargs["queryset"] = Group.objects.filter(name__in=STAFF_ROLES).exclude(name="General Manager")
        return super().formfield_for_manytomany(db_field,request,**kwargs)

    def get_form(self, request, obj=None, **kwargs):
        if obj is None and not request.user.is_superuser:
            kwargs["form"] = ManagerCreationForm
        base = super().get_form(request, obj, **kwargs)
        class RoleForm(base):
            def clean(self):
                data = super().clean()
                staff = data.get('is_staff', self.instance.is_staff)
                superuser = data.get('is_superuser', self.instance.is_superuser)
                groups = data.get('groups')
                perms = data.get('user_permissions')
                if (staff or not request.user.is_superuser) and not superuser and groups is not None:
                    names = list(groups.values_list('name', flat=True))
                    if len(names) != 1 or names[0] not in STAFF_ROLES or (not request.user.is_superuser and names[0] == "General Manager") or (perms is not None and perms.exists()):
                        raise forms.ValidationError('Assign exactly one staff department and no direct permissions.')
                return data
        return RoleForm

    def get_queryset(self, request):

        queryset = super().get_queryset(request)

        if not request.user.is_superuser:
            queryset = queryset.filter(is_staff=True,is_superuser=False).exclude(groups__name="General Manager").exclude(user_permissions__isnull=False)
        return queryset.exclude(
            Q(staff_profile__is_active=False)
            & Q(is_superuser=False)
        )

    def has_module_permission(self, request):

        return (
            executive(request.user)
        )

    def has_view_permission(self, request, obj=None):

        return self.has_module_permission(request) and (request.user.is_superuser or self.managed_target(request,obj))

    def has_add_permission(self, request):

        return self.has_module_permission(request)

    def has_change_permission(self, request, obj=None):

        if not self.has_module_permission(request):

            return False

        if not request.user.is_superuser and not self.managed_target(request,obj):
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

    @transaction.atomic
    def save_model(self, request, obj, form, change):

        if not request.user.is_superuser:
            if not executive(request.user) or (change and not self.managed_target(request,User.objects.select_for_update().get(pk=obj.pk))):
                raise PermissionDenied
            obj.is_staff = True
            obj.is_superuser = False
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