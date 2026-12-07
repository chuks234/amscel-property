import hashlib
import logging
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.contrib.auth.views import PasswordResetView, PasswordResetConfirmView
from django.core.cache import cache
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from .models import StaffProfile
from .signals import STAFF_ROLES

logger = logging.getLogger(__name__)


def eligible(user):
    if not (user.is_active and user.is_staff and user.has_usable_password() and user.email):
        return False
    if user.is_superuser:
        return True
    groups = list(user.groups.values_list('name', flat=True))
    return (len(groups) == 1 and groups[0] in STAFF_ROLES
            and not user.user_permissions.exists()
            and StaffProfile.objects.filter(user=user, is_active=True).exists())


class StaffToken(PasswordResetTokenGenerator):
    key_salt = 'amscel.staff.password.reset'

    def check_token(self, user, token):
        return bool(user and eligible(user) and super().check_token(user, token))


staff_token = StaffToken()


class StaffResetForm(PasswordResetForm):
    def get_users(self, email):
        users = list(get_user_model().objects.filter(email__iexact=email)[:2])
        if len(users) == 1 and eligible(users[0]):
            yield users[0]

    def save(self, **kwargs):
        # Never construct email links from an untrusted request Host header.
        domain = getattr(settings, 'STAFF_RESET_DOMAIN', '')
        if not domain and settings.DEBUG:
            domain = '127.0.0.1:8000'
        if not domain:
            logger.error('Staff password reset domain is not configured')
            return
        kwargs.update(domain_override=domain, use_https=not settings.DEBUG,
                      token_generator=staff_token)
        super().save(**kwargs)


@method_decorator(never_cache, name='dispatch')
class StaffResetView(PasswordResetView):
    form_class = StaffResetForm
    template_name = 'accounts/staff_reset.html'
    email_template_name = 'accounts/staff_reset_email.txt'
    subject_template_name = 'accounts/staff_reset_subject.txt'
    success_url = reverse_lazy('accounts:staff_reset_done')
    token_generator = staff_token

    def form_valid(self, form):
        ip = self.request.META.get('REMOTE_ADDR', '')
        email = form.cleaned_data['email'].strip().casefold()
        keys = ['staff-reset:' + hashlib.sha256(value.encode()).hexdigest()
                for value in ('ip:' + ip, 'email:' + email)]
        allowed = True
        for key, limit in zip(keys, (10, 3)):
            if cache.add(key, 1, timeout=900):
                count = 1
            else:
                try:
                    count = cache.incr(key)
                except ValueError:
                    allowed = False
                    continue
            if count > limit:
                allowed = False
        if not allowed:
            from django.shortcuts import redirect
            return redirect(self.success_url)
        return super().form_valid(form)


@method_decorator(never_cache, name='dispatch')
class StaffResetConfirmView(PasswordResetConfirmView):
    token_generator = staff_token
    template_name = 'accounts/staff_reset_confirm.html'
    success_url = reverse_lazy('accounts:staff_reset_complete')
    post_reset_login = False
