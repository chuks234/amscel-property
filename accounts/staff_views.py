from django.views.decorators.cache import never_cache
from .models import StaffBankDetails
from .staff_forms import StaffPersonalForm, StaffBankForm
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render, redirect

from .models import StaffProfile


class StaffPasswordChangeForm(PasswordChangeForm):

    def clean(self):
        cleaned_data = super().clean()

        password = cleaned_data.get("new_password1")

        if password and self.user.check_password(password):
            self.add_error(
                "new_password1",
                "Your new password must be different from your current password."
            )

        return cleaned_data


@login_required
def staff_change_password(request):

    if not request.user.is_staff or request.user.is_superuser:
        raise PermissionDenied

    profile, created = StaffProfile.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST":

        form = StaffPasswordChangeForm(
            request.user,
            request.POST
        )

        if form.is_valid():

            with transaction.atomic():
                user = form.save()

                profile.must_change_password = False
                profile.save(
                    update_fields=["must_change_password"]
                )

            update_session_auth_hash(request, user)

            return redirect("admin:index")

    else:

        form = StaffPasswordChangeForm(request.user)

    return render(
        request,
        "accounts/staff_change_password.html",
        {"form": form}
    )
    from django.views.decorators.cache import never_cache
from .models import StaffBankDetails
from .staff_forms import StaffPersonalForm, StaffBankForm


@login_required
@never_cache
def staff_profile(request):

    if not request.user.is_staff or request.user.is_superuser:
        raise PermissionDenied

    profile, created = StaffProfile.objects.get_or_create(
        user=request.user
    )

    if not profile.is_active:
        raise PermissionDenied

    bank = StaffBankDetails.objects.filter(
        staff=profile
    ).first()

    if request.method == "POST":

        personal_form = StaffPersonalForm(
            request.POST,
            instance=profile
        )

        bank_form = StaffBankForm(
            request.POST,
            instance=bank
        )

        if personal_form.is_valid() and bank_form.is_valid():

            with transaction.atomic():

                profile = personal_form.save(commit=False)
                profile.profile_completed = True
                profile.save()

                bank = bank_form.save(commit=False)
                bank.staff = profile

                if bank_form.has_changed():
                    bank.is_verified = False

                bank.save()

            return redirect("admin:index")

    else:

        personal_form = StaffPersonalForm(instance=profile)
        bank_form = StaffBankForm(instance=bank)

    return render(
        request,
        "accounts/staff_profile.html",
        {
            "personal_form": personal_form,
            "bank_form": bank_form,
            "profile": profile,
        }
    )