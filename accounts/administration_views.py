from django import forms
from django.contrib import admin, messages
from django.contrib.admin.models import LogEntry, ADDITION, CHANGE, DELETION
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.utils import timezone
from django.http import HttpResponse
from .models import AdministrativeRecord, StaffMeeting, StaffProfile
from .management_views import role
from .executive import executive
import csv
import logging
import smtplib
logger = logging.getLogger(__name__)

class RecordForm(forms.ModelForm):
    class Meta:
        model = AdministrativeRecord
        fields = ('category','title','details','date','amount')
        widgets = {'date':forms.DateInput(attrs={'type':'date'})}
    def clean_amount(self):
        value=self.cleaned_data['amount']
        if value is not None and value < 0: raise forms.ValidationError('Amount cannot be negative.')
        return value

class MeetingForm(forms.ModelForm):
    workers = forms.ModelMultipleChoiceField(queryset=StaffProfile.objects.none())
    class Meta:
        model = StaffMeeting
        fields = ('title','starts','venue','agenda','message')
        widgets = {'starts':forms.DateTimeInput(attrs={'type':'datetime-local'},format='%Y-%m-%dT%H:%M')}
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['workers'].queryset=StaffProfile.objects.filter(is_active=True,user__is_active=True,user__is_staff=True).exclude(email='').order_by('department','first_name')
    def clean_workers(self):
        workers=self.cleaned_data['workers']
        for worker in workers: validate_email(worker.email)
        return workers
    def clean_starts(self):
        value=self.cleaned_data['starts']
        if value <= timezone.now(): raise forms.ValidationError('Choose a future meeting time.')
        return value

def audit(user,obj,action,flag=CHANGE):
    LogEntry.objects.log_actions(user_id=user.pk,queryset=[obj],action_flag=flag,change_message=action)

@never_cache
@csrf_protect
def dashboard(request, kind='record', pk=None):
    u=request.user
    if not (executive(u) or role(u,'Admin Officer')): raise PermissionDenied
    if kind not in ('record','meeting'): raise PermissionDenied
    model=StaffMeeting if kind=='meeting' else AdministrativeRecord
    formclass=MeetingForm if kind=='meeting' else RecordForm
    obj=get_object_or_404(model,pk=pk) if pk else None
    if request.method=='POST':
        action=request.POST.get('action')
        with transaction.atomic():
            if pk: obj=get_object_or_404(model.objects.select_for_update(),pk=pk)
            if action=='save':
                if obj and obj.status not in ('draft','returned'): raise PermissionDenied
                form=formclass(request.POST,instance=obj)
                if form.is_valid():
                    new=obj is None
                    obj=form.save(commit=False)
                    if new: obj.owner=u
                    if kind=='meeting':
                        obj.recipients=[{'id':w.pk,'email':w.email} for w in form.cleaned_data['workers']]
                    obj.save(); audit(u,obj,'Saved',ADDITION if new else CHANGE)
                    return redirect('accounts:administration_detail',kind=kind,pk=obj.pk)
            elif obj:
                if action=='delete' and u.is_superuser and request.POST.get('confirm')=='yes' and obj.status!='sending':
                    audit(u,obj,'CEO deleted record',DELETION); obj.delete()
                    return redirect('accounts:administration_kind',kind=kind)
                if action=='submit' and obj.status in ('draft','returned'): obj.status='pending'
                elif action in ('approve','return','reject') and executive(u) and obj.status=='pending': obj.status={'approve':'approved','return':'returned','reject':'rejected'}[action]
                elif action=='send' and kind=='meeting' and obj.status in ('approved','partial'):
                    if obj.starts <= timezone.now(): raise PermissionDenied('Meeting time has passed.')
                    obj.status='sending'
                else: raise PermissionDenied
                obj.save(); audit(u,obj,action)
                if action!='send': return redirect('accounts:administration_detail',kind=kind,pk=obj.pk)
            else: raise PermissionDenied
        if action=='send':
            # Reserve each recipient before SMTP; ambiguous failures are not retried automatically.
            for recipient in obj.recipients:
                key=str(recipient['id'])
                with transaction.atomic():
                    obj=model.objects.select_for_update().get(pk=pk)
                    if obj.delivery.get(key) in ('sent','sending'): continue
                    if obj.delivery.get(key)=='uncertain' and request.POST.get('retry_uncertain')!='yes': continue
                    if not StaffProfile.objects.filter(pk=recipient['id'],email=recipient['email'],is_active=True,user__is_active=True,user__is_staff=True).exists():
                        obj.delivery[key]='inactive'; obj.save(); continue
                    obj.delivery[key]='sending'; obj.save()
                try:
                    count=send_mail(obj.title, f'{obj.message}\n\nMeeting: {obj.title}\nTime: {timezone.localtime(obj.starts):%d %B %Y %H:%M %Z}\nVenue: {obj.venue}\nAgenda: {obj.agenda}',None,[recipient['email']],fail_silently=False)
                    result='sent' if count==1 else 'uncertain'
                except (smtplib.SMTPAuthenticationError, smtplib.SMTPSenderRefused, smtplib.SMTPRecipientsRefused, smtplib.SMTPConnectError, smtplib.SMTPDataError) as exc:
                    result='failed'
                    logger.warning('Meeting %s recipient %s SMTP failure: %s code %s', pk, key, type(exc).__name__, getattr(exc,'smtp_code','unknown'))
                except Exception as exc:
                    result='uncertain'
                    logger.warning('Meeting %s recipient %s unconfirmed: %s', pk, key, type(exc).__name__)
                with transaction.atomic():
                    obj=model.objects.select_for_update().get(pk=pk); obj.delivery[key]=result; obj.save(); audit(u,obj,'Email recipient '+key+': '+result)
            with transaction.atomic():
                obj=model.objects.select_for_update().get(pk=pk); obj.status='sent' if all(obj.delivery.get(str(r['id']))=='sent' for r in obj.recipients) else 'partial'; obj.save()
            return redirect('accounts:administration_detail',kind=kind,pk=pk)
    else:
        initial={'workers':[r['id'] for r in obj.recipients]} if obj and kind=='meeting' else {}
        form=formclass(instance=obj,initial=initial)
    rows=model.objects.order_by('-updated')
    if request.GET.get('export')=='csv' and kind=='record':
        response=HttpResponse(content_type='text/csv'); response['Content-Disposition']='attachment; filename="administrative-records.csv"'
        writer=csv.writer(response); writer.writerow(['Category','Title','Date','Details','Amount','Status'])
        def safe(v):
            s=str(v or ''); return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
        for r in rows: writer.writerow([safe(v) for v in (r.category,r.title,r.date,r.details,r.amount,r.status)])
        return response
    logs=LogEntry.objects.filter(content_type__in=ContentType.objects.get_for_models(AdministrativeRecord,StaffMeeting).values()).order_by('-action_time')[:100] if executive(u) else []
    delivery_rows=[{'email':r['email'],'status':{'sent':'Accepted by mail server','failed':'Failed — retry available','uncertain':'Unconfirmed — check before retry','inactive':'Inactive or changed email','sending':'Sending'}.get(obj.delivery.get(str(r['id'])),'Not sent')} for r in obj.recipients] if obj and kind=='meeting' else []
    return render(request,'accounts/administration.html',{**admin.site.each_context(request),'title':'Administrative management','kind':kind,'delivery_rows':delivery_rows,'obj':obj,'form':form,'rows':rows[:200],'executive':executive(u),'logs':logs,'workers':StaffProfile.objects.filter(is_active=True).values('first_name','last_name','department','email')[:500]})
