import hashlib
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from .models import SalesLead, SalesFollowup, StaffProfile, MonthlyPayroll, PayrollRecommendation
from .payroll_actions import validate_payroll
from properties.models import Property
from careers.models import CareerApplication
from enquiries.models import Enquiry
from inspections.models import Inspection
from investments.models import InvestmentApplication
from clients.models import Client, ClientPayment


def role(user, name):
    return user.is_authenticated and user.is_active and user.is_staff and (user.is_superuser or (list(user.groups.values_list('name',flat=True)) == [name] and not user.user_permissions.exists() and StaffProfile.objects.filter(user=user,is_active=True).exists()))


def fingerprint(payroll):
    return hashlib.sha256(repr((payroll.updated_at, list(payroll.entries.order_by('pk').values_list('pk','staff_id','salary','allowance','deduction','employee_name','bank_name','account_name','account_number')))).encode()).hexdigest()


@never_cache
def dashboard(request):
    manager = role(request.user,'General Manager')
    if not manager and not role(request.user,'Sales Officer'):
        raise PermissionDenied
    leads = SalesLead.objects.all() if manager else SalesLead.objects.filter(owner=request.user)
    counts = [('Sales leads',leads.count()),('Submitted sales',leads.filter(status='submitted').count()),('Available properties',Property.objects.filter(status='available').count())]
    payrolls = []
    if manager:
        counts += [(label,model.objects.count()) for label,model in [('Career applications',CareerApplication),('Enquiries',Enquiry),('Inspections',Inspection),('Investments',InvestmentApplication),('Clients',Client),('Client payments',ClientPayment)]]
        counts.append(('Active staff',StaffProfile.objects.filter(is_active=True).count()))
        for p in MonthlyPayroll.objects.order_by('-year','-month'):
            payrolls.append({'pk':p.pk,'label':str(p),'status':p.status,'total':sum(e.net_salary for e in p.entries.all()),'entries':p.entries.select_related('staff'),'recommended':PayrollRecommendation.objects.filter(payroll=p,fingerprint=fingerprint(p)).exists()})
    return render(request,'accounts/management_dashboard.html',{**admin.site.each_context(request),'title':'General Manager dashboard' if manager else 'Sales dashboard','manager':manager,'counts':counts,'payrolls':payrolls})


@never_cache
@require_POST
@transaction.atomic
def review(request, pk):
    if not role(request.user,'General Manager') or request.user.is_superuser:
        raise PermissionDenied
    p=get_object_or_404(MonthlyPayroll.objects.select_for_update(),pk=pk,status='submitted')
    if request.POST.get('action') == 'return':
        p.status='draft'; p.save(update_fields=['status','updated_at'])
    elif request.POST.get('action') == 'recommend':
        error=validate_payroll(p,check_snapshot=True)
        if error:
            from django.contrib import messages
            messages.error(request,error)
            return redirect('accounts:management_dashboard')
        PayrollRecommendation.objects.create(payroll=p,reviewer=request.user,fingerprint=fingerprint(p))
    else:
        raise PermissionDenied
    from django.contrib.admin.models import LogEntry, CHANGE
    from django.contrib.contenttypes.models import ContentType
    LogEntry.objects.create(user=request.user,content_type=ContentType.objects.get_for_model(p),object_id=str(p.pk),object_repr=str(p),action_flag=CHANGE,change_message='Manager payroll '+request.POST['action'])
    return redirect('accounts:management_dashboard')
