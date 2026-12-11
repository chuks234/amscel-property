from django.shortcuts import redirect
from django.urls import reverse
from django.core.exceptions import PermissionDenied

from .models import StaffProfile
from .signals import STAFF_ROLES


class StaffPasswordMiddleware:

    def __init__(self, get_response):

        self.get_response = get_response

    def __call__(self, request):

        user = request.user

        if (
            user.is_authenticated
            and user.is_staff
            and not user.is_superuser
        ):

            password_path = reverse(
                "accounts:staff_change_password"
            )

            profile_path = reverse(
                "accounts:staff_profile"
            )

            logout_paths = [
                reverse("accounts:logout"),
                reverse("admin:logout"),
            ]

            if request.path_info in logout_paths:

                return self.get_response(request)

            profile, created = (
                StaffProfile.objects.get_or_create(
                    user=user
                )
            )

            if not user.is_active or not profile.is_active:

                raise PermissionDenied(
                    "Your staff account is inactive."
                )

            groups = list(
                user.groups.values_list(
                    "name", flat=True
                )
            )

            if (
                len(groups) != 1
                or groups[0] not in STAFF_ROLES
            ):

                raise PermissionDenied(
                    "Contact the administrator to "
                    "assign your staff department."
                )

            if user.user_permissions.exists():

                raise PermissionDenied(
                    "Invalid staff permission configuration. "
                    "Contact the administrator."
                )

            department = STAFF_ROLES[groups[0]]

            if profile.department != department:

                StaffProfile.objects.filter(
                    pk=profile.pk
                ).update(
                    department=department
                )

            if profile.must_change_password:

                if request.path_info != password_path:

                    return redirect(
                        "accounts:staff_change_password"
                    )

            elif not profile.profile_completed:

                if request.path_info not in [
                    profile_path,
                    password_path,
                ]:

                    return redirect(
                        "accounts:staff_profile"
                    )

        if user.is_authenticated and user.is_staff and not user.is_superuser and request.path_info == reverse('admin:index') and user.groups.filter(name='Admin Officer').exists():
            return redirect('accounts:administration')

        if user.is_authenticated and user.is_staff and not user.is_superuser and request.path_info == reverse('admin:index') and user.groups.filter(name__in=['General Manager','Sales Officer']).exists():
            return redirect('accounts:management_dashboard')

        return self.get_response(request)