from django import forms
from django.contrib import admin, messages
from django.db import transaction
from django.shortcuts import render, redirect
from django.core import signing
from .models import MonthlyPayroll

class RecoveryForm(forms.Form):
    reason = forms.CharField(max_length=1000, widget=forms.Textarea)
    confirmed = forms.BooleanField(label='No payment initiated or pending; all previous exports withdrawn')
    token = forms.CharField(widget=forms.HiddenInput)

@admin.action(description='Recover approved unpaid payroll to draft')
def recover_approved(modeladmin, request, queryset):
    if not request.user.is_superuser or request.method != 'POST' or queryset.count() != 1:
        return
    obj = queryset.first()
    if obj.status != 'approved':
        modeladmin.message_user(request, 'Only approved unpaid payroll can be recovered.', messages.ERROR)
        return
    stamp = [obj.pk, str(obj.approved_at), request.user.pk]
    form = RecoveryForm(request.POST if 'confirm_recovery' in request.POST else None, initial={'token': signing.dumps(stamp, salt='payroll-recovery')})
    if form.is_valid():
        try:
            token = signing.loads(form.cleaned_data['token'], salt='payroll-recovery', max_age=900)
        except signing.BadSignature:
            token = None
        with transaction.atomic():
            locked = MonthlyPayroll.objects.select_for_update().get(pk=obj.pk)
            if token != [locked.pk, str(locked.approved_at), request.user.pk] or locked.status != 'approved' or locked.paid_at or locked.payment_reference:
                form.add_error(None, 'Payroll changed or confirmation expired. Restart the action.')
            else:
                modeladmin.log_change(request, locked, 'Approved payroll recovered: ' + form.cleaned_data['reason'] + '; previous approval: ' + str(locked.approved_at))
                locked.status = 'draft'
                locked.approved_at = None
                locked.approved_by = None
                locked.save(update_fields=['status','approved_at','approved_by','updated_at'])
                return redirect('admin:accounts_monthlypayroll_changelist')
    return render(request, 'admin/payroll_recovery.html', {**modeladmin.admin_site.each_context(request), 'form': form, 'payroll': obj})
