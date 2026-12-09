from django.urls import reverse
from datetime import date
from decimal import Decimal
from io import BytesIO
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.http import FileResponse, HttpResponse, Http404
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_protect
from django.contrib import messages
from django.shortcuts import redirect
from django.contrib.admin.models import LogEntry
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from .expense_models import ExpenseAuditArchive
from .management_views import role
from .expense_models import OfficeExpense

def can_view(user):
    return role(user,'Accountant') or role(user,'General Manager')

def can_edit(user):
    return can_view(user)

@never_cache
@require_GET
def report(request):
    if not can_view(request.user):
        raise PermissionDenied
    today = timezone.localdate()
    period = request.GET.get('period','month')
    end = today
    if period == 'custom':
        try:
            start = date.fromisoformat(request.GET.get('start',''))
            end = date.fromisoformat(request.GET.get('end',''))
        except ValueError:
            return HttpResponse('Enter valid start and end dates.',status=400)
    elif period == 'calendar':
        start = date(today.year,1,1)
    elif period in ('month','six','year'):
        months = {'month':1,'six':6,'year':12}[period]
        index = today.year*12+today.month-1-(months-1)
        start = date(index//12,index%12+1,1)
    else:
        return HttpResponse('Invalid period.',status=400)
    if start > end:
        return HttpResponse('Start date must precede end date.',status=400)
    qs = OfficeExpense.objects.filter(date__range=(start,end)).select_related('recorded_by')
    rows = list(qs)
    total = sum((r.amount for r in rows),Decimal('0.00'))
    categories = {}
    for r in rows:
        categories[r.category] = categories.get(r.category,Decimal('0.00')) + r.amount
    fmt = request.GET.get('format')
    if fmt == 'xlsx':
        from openpyxl import Workbook
        from openpyxl.styles import Font
        wb=Workbook(); ws=wb.active; ws.title='Expenses'
        def append(values):
            ws.append(values)
            for cell in ws[ws.max_row]:
                if isinstance(cell.value,str): cell.data_type='s'
        append(['AMSCEL PROPERTY LIMITED',str(start),str(end)])
        append(['Reference','Date','Category','Description','Recipient','Method','Payment reference','Recorded by','Amount (NGN)'])
        for r in rows:
            append([str(r.reference),str(r.date),r.category,r.description,r.recipient,r.payment_method,r.payment_reference,r.recorded_by.get_username(),r.amount])
        append(['Grand total','','','','','','','',total]); ws.freeze_panes='A3'
        for cell in ws[2]: cell.font=Font(bold=True)
        for col in 'ABCDEFGHI': ws.column_dimensions[col].width=24
        for cell in ws['I'][2:]: cell.number_format='#,##0.00'
        out=BytesIO(); wb.save(out); out.seek(0)
        return FileResponse(out,as_attachment=True,filename=f'AMSCEL_expenses_{start}_{end}.xlsx')
    if fmt == 'pdf':
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, LongTable, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from xml.sax.saxutils import escape
        out=BytesIO(); styles=getSampleStyleSheet()
        def p(s): return Paragraph(escape(str(s)),styles['BodyText'])
        data=[[p(x) for x in ('Date','Category','Description','Recipient','Amount (NGN)')]]
        for r in rows: data.append([p(r.date),p(r.category),p(r.description),p(r.recipient),p(f'{r.amount:,.2f}')])
        table=LongTable(data,colWidths=[80,120,270,150,100],repeatRows=1,splitInRow=1)
        table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#D4AF37')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),0.3,colors.grey)]))
        SimpleDocTemplate(out,pagesize=landscape(A4),leftMargin=36,rightMargin=36).build([Paragraph('AMSCEL PROPERTY LIMITED — Office expenses',styles['Title']),p(f'{start} to {end} | Grand total: NGN {total:,.2f}'),Spacer(1,12),table]); out.seek(0)
        return FileResponse(out,as_attachment=True,filename=f'AMSCEL_expenses_{start}_{end}.pdf')
    audit = []
    if role(request.user,'General Manager'):
        from django.contrib.admin.models import LogEntry
        from django.contrib.contenttypes.models import ContentType
        audit = expense_logs()
        if is_ceo(request.user) and request.GET.get('archived') == '1':
            audit = audit.filter(pk__in=ExpenseAuditArchive.objects.values('log_id'))
        else:
            audit = audit.exclude(pk__in=ExpenseAuditArchive.objects.values('log_id'))
        audit = audit[:100]
    return render(request,'accounts/expense_report.html',{**admin.site.each_context(request),'title':'Office expense report','rows':rows,'total':total,'categories':categories.items(),'period':period,'start':start,'end':end,'audit':audit,'can_edit_expense':can_edit(request.user),'ceo':is_ceo(request.user),'show_archived':is_ceo(request.user) and request.GET.get('archived') == '1'})

@never_cache
@require_GET
def receipt(request,pk):
    if not can_view(request.user): raise PermissionDenied
    obj=get_object_or_404(OfficeExpense,pk=pk)
    if not obj.receipt: raise Http404
    try: f=obj.receipt.open('rb')
    except FileNotFoundError: raise Http404
    return FileResponse(f,as_attachment=True,filename=obj.receipt.name.rsplit('/',1)[-1],content_type='application/octet-stream')


def is_ceo(user):
    return user.is_authenticated and user.is_active and user.is_staff and user.is_superuser

def expense_logs():
    return LogEntry.objects.filter(content_type=ContentType.objects.get_for_model(OfficeExpense)).select_related('user').order_by('-action_time')

@never_cache
@require_POST
@csrf_protect
def archive_audit(request):
    if not is_ceo(request.user):
        raise PermissionDenied
    archived = request.POST.get('archived') == '1'
    destination = reverse('accounts:expense_report') + ('?archived=1' if archived else '')
    action = request.POST.get('action', 'archive')
    if action not in ('archive', 'delete') or (archived and action == 'archive'):
        return HttpResponse('Invalid action.', status=400)
    if request.POST.get('confirm') != 'yes':
        messages.error(request, 'Confirm the action first.')
        return redirect(destination)
    target = request.POST.get('log_id', '')
    if target != 'all' and (not target.isascii() or not target.isdigit() or len(target)>18):
        return HttpResponse('Invalid audit record.', status=400)
    with transaction.atomic():
        logs = expense_logs().select_related(None).select_for_update().order_by('pk')
        markers = ExpenseAuditArchive.objects.values('log_id')
        logs = logs.filter(pk__in=markers) if archived else logs.exclude(pk__in=markers)
        if target != 'all':
            logs = logs.filter(pk=int(target))
        ids = list(logs.values_list('pk', flat=True))
        if action == 'archive':
            ExpenseAuditArchive.objects.bulk_create([ExpenseAuditArchive(log_id=i, archived_by=request.user) for i in ids], ignore_conflicts=True)
        else:
            ExpenseAuditArchive.objects.filter(log_id__in=ids).delete()
            expense_logs().filter(pk__in=ids).delete()
    messages.success(request, f'{len(ids)} expense audit entries ' + ('archived.' if action == 'archive' else 'permanently deleted.'))
    return redirect(destination)
