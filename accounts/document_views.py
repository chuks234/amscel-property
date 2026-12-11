from io import BytesIO
from datetime import date
from decimal import Decimal
from xml.sax.saxutils import escape
from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.core.mail import EmailMessage
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .management_views import role
from .executive import executive
from .models import StaffProfile, OfficeDocument, DocumentSettings, ExecutiveSignature

BRAND = {'company':'AMSCEL PROPERTY LIMITED','address':'Suite 305/306, Rock of Ages Mall, Utako, Abuja, Nigeria','contact':'+2347089966188 | amscelproperties@gmail.com','footer':'AMSCEL PROPERTY LIMITED','terms':'Employment duties: Perform assigned duties professionally.\nProbation: Three months, subject to review.\nWorking hours: Monday to Friday, 8 AM to 5 PM, with rest breaks.\nAnnual leave: 21 working days, subject to law and policy.\nConfidentiality: Protect company and customer information.\nNotice: One month after confirmation, subject to law.\nAcceptance: Return signed acceptance within seven days.'}
SIGNERS=[("both","Chief Executive Officer / General Manager"),("ceo","Chief Executive Officer"),("gm","General Manager"),("authorised","Authorised Signatory"),("none","")]
CLOSING="We look forward to welcoming you to AMSCEL Property Limited. Kindly sign and return a copy of this letter within the stipulated period. We wish you a successful career with the company."

class LetterForm(forms.Form):
    signature_designation=forms.ChoiceField(choices=SIGNERS,required=False)
    company=forms.CharField(max_length=150)
    address=forms.CharField(max_length=300,required=False)
    contact=forms.CharField(max_length=250,required=False)
    footer=forms.CharField(max_length=250,required=False)
    recipient=forms.CharField(max_length=250,required=False)
    email=forms.EmailField(required=False)
    subject=forms.CharField(max_length=200,required=False)
    position=forms.CharField(max_length=150,required=False)
    department=forms.CharField(max_length=150,required=False)
    employment_type=forms.CharField(max_length=150,required=False)
    commencement=forms.DateField(required=False,widget=forms.DateInput(attrs={'type':'date'}))
    remuneration=forms.DecimalField(required=False,min_value=0,max_digits=14,decimal_places=2)
    commission_applicable=forms.BooleanField(required=False,label='Commission applicable')
    commission_percentage=forms.DecimalField(required=False,min_value=0,max_value=100,max_digits=5,decimal_places=2,label='Commission percentage (%)')
    commission_terms=forms.CharField(required=False,max_length=2000,widget=forms.Textarea,label='Commission conditions',help_text='Specify the eligible sales, calculation basis and payment conditions.')
    employment_status=forms.ChoiceField(choices=[("confirmed","Confirmed employment — no probation"),("probation","Subject to probation")],required=False)
    introduction=forms.CharField(required=False,max_length=2000,widget=forms.Textarea)
    closing=forms.CharField(required=False,max_length=2000,widget=forms.Textarea)
    probation=forms.CharField(max_length=150,required=False)
    terms=forms.CharField(max_length=12000,required=False,widget=forms.Textarea,help_text='Edit or remove any line; add new conditions on separate lines.')
    body=forms.CharField(max_length=20000,required=False,widget=forms.Textarea)
    watermark=forms.BooleanField(required=False)
    def __init__(self,*args,offer=False,**kwargs):
        super().__init__(*args,**kwargs)
        if offer:
            self.fields.pop('signature_designation')
            for k in ('recipient','position','department','employment_type','commencement','remuneration'): self.fields[k].required=True
            self.fields.pop('body')
        else:
            for k in ('position','department','employment_type','commencement','remuneration','probation','terms','employment_status','introduction','closing','commission_applicable','commission_percentage','commission_terms'): self.fields.pop(k)
    def clean(self):
        d=super().clean()
        if 'employment_status' in self.fields:
            if d.get('commission_applicable'):
                if d.get('commission_percentage') is None or d['commission_percentage'] <= 0:
                    self.add_error('commission_percentage','Enter a commission percentage greater than zero and no more than 100.')
                if not d.get('commission_terms'):
                    self.add_error('commission_terms','Enter the commission calculation and payment conditions.')
            else:
                d['commission_percentage']=None
                d['commission_terms']=''
            status=d.get('employment_status') or ('probation' if d.get('probation') else 'confirmed')
            d['employment_status']=status
            if status=='confirmed':
                d['probation']=''
                d['terms']='\n'.join(line.replace('after confirmation, ','') for line in d.get('terms','').splitlines() if not line.strip().lower().startswith('probation:'))
            elif not d.get('probation'): self.add_error('probation','Enter the probation period.')
        return d

def defaults():
    obj=DocumentSettings.objects.filter(pk=1).first()
    return {**BRAND,**{k:v for k,v in (obj.data if obj else {}).items() if v or k not in ('company','address','contact')}}

def allowed(u): return executive(u) or role(u,'HR Officer') or role(u,'Accountant') or role(u,'Admin Officer')
def offers(u): return executive(u) or role(u,'HR Officer')
def scope(u):
    qs=OfficeDocument.objects.filter(Q(employee__isnull=True)|Q(employee__is_active=True))
    if executive(u): return qs
    return qs.filter(Q(kind='letter',owner=u)|Q(kind='offer',employee__is_active=True)) if offers(u) else qs.filter(kind='letter',owner=u)
def can_delete_document(u, doc):
    if doc.kind=='letter':
        if executive(u): return True
        if role(u,'Admin Officer'):
            return doc.owner_id==u.pk and doc.status=='draft' and not any(e.get('action') in ('submitted','approved','email submitted') for e in doc.history)
    return u.is_superuser or (doc.status in ('draft','returned') and (executive(u) or doc.owner_id == u.pk))

def event(doc,u,action,reason=''):
    doc.history=[*doc.history,{'actor':u.get_username(),'action':action,'time':timezone.now().isoformat(),'reason':reason}]
def page(r,**ctx): return render(r,'accounts/documents.html',{**admin.site.each_context(r),'title':'Company documents','executive':executive(r.user),'offers':offers(r.user),'admin_officer':role(r.user,'Admin Officer'),'has_signature':ExecutiveSignature.objects.filter(user=r.user).exists() if executive(r.user) else False,**ctx})
def logo(): return str(settings.BASE_DIR/'static/images/amscel-logo-transparent.png')
def content(d):
    lines=[]
    for k,label in [('recipient',''),('subject',''),('position','Position'),('department','Department'),('employment_type','Employment type'),('commencement','Commencement date'),('remuneration','Monthly remuneration (NGN)'),('probation','Probation'),('terms','Terms and conditions'),('body','')]:
        if d.get(k) not in (None,''): lines.extend(([label+':'] if label else [])+str(d[k]).splitlines())
    return lines

def pdf_bytes(doc, signature=None, signer='', designation='', signing_date=''):
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.lib.colors import HexColor
    d=doc.data; out=BytesIO(); styles=getSampleStyleSheet()
    def frame(c,p):
        from reportlab.lib.styles import ParagraphStyle
        c.drawImage(logo(),42,748,75,76,mask='auto',preserveAspectRatio=True)
        navy=HexColor('#10233F'); gold=HexColor('#D4AF37')
        def header_line(value, font, size, leading, color, y):
            style=ParagraphStyle('brand',fontName=font,fontSize=size,leading=leading,textColor=color,alignment=1)
            block=Paragraph(escape(str(value)),style)
            _,h=block.wrap(420,100)
            block.drawOn(c,130,y-h)
            return y-h-3
        y=header_line(d['company'],'Times-Bold',23,25,navy,820)
        y=header_line(d.get('address',''),'Helvetica',11,13,navy,y)
        y=header_line(d.get('contact',''),'Helvetica',11,13,navy,y)
        c.setStrokeColor(navy); c.setLineWidth(2.5); c.line(42,729,553,729)
        c.setStrokeColor(gold); c.setLineWidth(1.5); c.line(42,725,553,725); c.line(42,45,553,45)
        c.setFont('Helvetica',9); c.setFillColor(navy); c.drawCentredString(297,30,d.get('footer','')[:110])
        if d.get('watermark'):
            c.saveState(); c.setFillAlpha(.06); c.drawImage(logo(),170,320,255,190,mask='auto',preserveAspectRatio=True); c.restoreState()
    story=[]
    if doc.kind=='offer':
        story.append(Paragraph('OFFER OF EMPLOYMENT',styles['Heading1'])); story.append(Paragraph(f'AMSCEL/HR/{doc.created.year}/{doc.pk:04d}',styles['Normal']))
        if not signature: story.append(Paragraph('DRAFT — NOT APPROVED',styles['Heading2']))
    def para(text,style='BodyText'):
        story.append(Paragraph(escape(str(text)),styles[style]))
    if doc.kind=='offer':
        para(d.get('recipient',''))
        para('Dear '+d.get('recipient','').split(' — ')[0]+',')
        status=d.get('employment_status') or ('probation' if d.get('probation') else 'confirmed')
        intro=d.get('introduction') or ('We are pleased to offer you employment with AMSCEL Property Limited as '+d.get('position','')+'. '+('Your appointment is subject to probation.' if status=='probation' else 'Your appointment is confirmed from your commencement date, without probation.')+' Your employment details and terms are outlined below.')
        para(intro); story.append(Spacer(1,8))
        for key,label in [('position','Position'),('department','Department'),('employment_type','Employment type'),('commencement','Commencement date'),('remuneration','Monthly remuneration (NGN)'),('probation','Probation period')]:
            val=d.get(key)
            if key=='probation' and status!='probation': continue
            if val in (None,''): continue
            if key=='commencement': val=date.fromisoformat(str(val)).strftime('%d %B %Y')
            if key=='remuneration': val=f'{Decimal(str(val)):,.2f}'
            story.append(Paragraph('<b>'+label+':</b> '+escape(str(val)),styles['BodyText']))
            if key=='remuneration' and d.get('commission_applicable') and d.get('commission_percentage') not in (None,''):
                rate=format(Decimal(str(d['commission_percentage'])).normalize(),'f')
                story.append(Paragraph('<b>Commission:</b> '+escape(rate)+'%',styles['BodyText']))
                if d.get('commission_terms'): para(d['commission_terms'])
        para('Terms and conditions','Heading2')
        terms=[x.strip() for x in d.get('terms','').splitlines() if x.strip() and not (status=='confirmed' and x.strip().lower().startswith('probation:'))]
        for i,line in enumerate(terms,1): para(f'{i}. {line}')
        para(d.get('closing') or 'We look forward to welcoming you to AMSCEL Property Limited and wish you a successful career with the company.')
        para('Yours faithfully,')
    else:
        for line in content(d):
            if line.strip(): para(line)
    if signature:
        from reportlab.platypus import KeepTogether
        story.append(KeepTogether([Spacer(1,12),Paragraph('For AMSCEL Property Limited',styles['Normal']),Image(BytesIO(signature),width=110,height=45,kind='proportional'),Paragraph('<b>'+escape(signer)+'</b>',styles['Normal']),Paragraph(escape(designation),styles['Normal']),Paragraph('Date: '+escape(signing_date),styles['Normal'])]))
    if doc.kind=='offer':
        para('Employee acceptance','Heading2'); para('I accept the offer and the terms stated in this letter.'); para('Name: ______________________________'); para('Signature: _____________________ Date: __________')
    if doc.kind=='letter' and not signature and dict(SIGNERS).get(d.get('signature_designation','both')):
        if not any(d.get(k) for k in ('recipient','subject','body')): story.append(Spacer(1,480))
        from reportlab.platypus import KeepTogether
        story.append(KeepTogether([Paragraph('For: AMSCEL PROPERTY LIMITED',styles['Normal']),Spacer(1,30),Paragraph('________________________________',styles['Normal']),Paragraph('Authorised Signature',styles['Normal']),Paragraph(escape(dict(SIGNERS)[d.get('signature_designation','both')]),styles['Normal']),Paragraph('Date: __________________',styles['Normal'])]))
    if not story: story=[Spacer(1,1)]
    SimpleDocTemplate(out,pagesize=A4,topMargin=128,bottomMargin=65,leftMargin=42,rightMargin=42).build(story,onFirstPage=frame,onLaterPages=frame)
    return out.getvalue()

@never_cache
@require_http_methods(['GET','POST'])
def documents(r,pk=None,kind=None):
    if not allowed(r.user): raise PermissionDenied
    if pk is None:
        if r.method != 'GET': raise PermissionDenied
        if kind=='offer' and not offers(r.user): raise PermissionDenied
        return page(r,section=kind,docs=[{'doc': item, 'can_delete': can_delete_document(r.user,item)} for item in (scope(r.user).filter(kind=kind) if kind else scope(r.user)).order_by('-created')],employees=StaffProfile.objects.filter(is_active=True) if kind=='offer' else [])
    doc=get_object_or_404(scope(r.user),pk=pk)
    if r.method=='GET': return page(r,doc=doc,can_delete=can_delete_document(r.user,doc),form=LetterForm(initial={**defaults(), 'signature_designation':'both','closing':CLOSING,**doc.data,'employment_status':doc.data.get('employment_status') or ('probation' if doc.data.get('probation') else 'confirmed')},offer=doc.kind=='offer') if doc.status in ('draft','returned') else None)
    action=r.POST.get('action')
    with transaction.atomic():
        doc=get_object_or_404(scope(r.user).select_for_update(),pk=pk)
        if action=='save' and doc.status in ('draft','returned'):
            form=LetterForm(r.POST,offer=doc.kind=='offer')
            if not form.is_valid(): return page(r,doc=doc,can_delete=can_delete_document(r.user,doc),form=form)
            doc.data={k:str(v) if v is not None and not isinstance(v,(str,bool)) else v for k,v in form.cleaned_data.items()}; event(doc,r.user,'edited')
        elif action=='submit' and (doc.kind=='offer' or (doc.kind=='letter' and role(r.user,'Admin Officer'))) and doc.status in ('draft','returned'):
            if not LetterForm(doc.data,offer=doc.kind=='offer').is_valid() or (doc.kind=='letter' and not doc.data.get('body','').strip()):
                messages.error(r,'Complete and save the document first.'); return redirect('accounts:document_detail',pk=pk)
            doc.status='pending'; event(doc,r.user,'submitted')
        elif action=='approve' and executive(r.user) and doc.kind in ('offer','letter') and doc.status in ('pending','draft','returned'):
            form=LetterForm(doc.data,offer=doc.kind=='offer')
            if not form.is_valid() or (doc.kind=='letter' and not doc.data.get('body','').strip()):
                messages.error(r,'Complete and save the document first.'); return redirect('accounts:document_detail',pk=pk)
            if not r.user.check_password(r.POST.get('password','')):
                messages.error(r,'Incorrect password.'); return redirect('accounts:document_detail',pk=pk)
            reason=r.POST.get('reason','').strip()[:500]
            if doc.kind=='offer' and doc.owner_id==r.user.pk and not reason:
                messages.error(r,'Enter a reason for approving your own document.'); return redirect('accounts:document_detail',pk=pk)
            sig=ExecutiveSignature.objects.filter(user=r.user).first()
            if not sig:
                messages.error(r,'Upload your own signature in settings before signing.'); return redirect('accounts:document_detail',pk=pk)
            profile=StaffProfile.objects.filter(user=r.user).first()
            name=' '.join(part.strip() for part in (profile.first_name,profile.middle_name,profile.last_name) if part.strip()) if profile and profile.first_name.strip() and profile.last_name.strip() else ''
            if not name and r.user.first_name.strip() and r.user.last_name.strip():
                name=r.user.get_full_name().strip()
            if not name:
                messages.error(r,'Complete your first and last name in your staff profile or user account before signing.'); return redirect('accounts:document_detail',pk=pk)
            designation='Chief Executive Officer' if r.user.is_superuser else 'General Manager'
            doc.data={k:str(v) if v is not None and not isinstance(v,(str,bool)) else v for k,v in form.cleaned_data.items()}
            doc.pdf=pdf_bytes(doc,bytes(sig.image),name,designation,timezone.localdate().strftime('%d %B %Y')); doc.status='approved'; event(doc,r.user,'approved',reason)
        elif action=='return' and executive(r.user) and doc.status=='pending': doc.status='returned'; event(doc,r.user,'returned',r.POST.get('reason','')[:500])
        elif action=='send' and (not role(r.user,'Admin Officer') or (doc.status in ('approved','sent') and doc.pdf)) and ((doc.kind=='letter' and doc.status in ('draft','returned','pending','approved','sent')) or (doc.kind=='offer' and doc.status in ('approved','sent') and doc.pdf)) and doc.data.get('email'):
            mail=EmailMessage('Offer of employment – AMSCEL' if doc.kind=='offer' else 'Official correspondence – AMSCEL', 'Please find the document attached.',settings.DEFAULT_FROM_EMAIL,[doc.data['email']]); mail.attach('AMSCEL-'+doc.kind+'.pdf',bytes(doc.pdf) if doc.pdf else pdf_bytes(doc),'application/pdf')
            try:
                if mail.send()!=1: raise RuntimeError('Email not accepted')
            except Exception:
                event(doc,r.user,'email failed'); doc.save(); messages.error(r,'Email failed. Check mail configuration.'); return redirect('accounts:document_detail',pk=pk)
            if doc.pdf: doc.status='sent'
            event(doc,r.user,'email submitted')
        elif action=='delete' and can_delete_document(r.user,doc):
            from django.contrib.admin.models import LogEntry, DELETION
            from django.contrib.contenttypes.models import ContentType
            LogEntry.objects.create(user=r.user,content_type=ContentType.objects.get_for_model(doc),object_id=str(doc.pk),object_repr=str(doc.reference),action_flag=DELETION,change_message='Document deleted'); kind = doc.kind; doc.delete(); messages.success(r,'Document deleted.'); return redirect('accounts:offers' if kind=='offer' else 'accounts:letterheads')
        else: raise PermissionDenied
        doc.save()
    return redirect('accounts:document_detail',pk=pk)

@never_cache
@require_http_methods(['POST'])
def create(r):
    if not allowed(r.user): raise PermissionDenied
    kind=r.POST.get('kind'); d=defaults(); employee=None
    if kind=='offer' and offers(r.user):
        employee=get_object_or_404(StaffProfile,pk=r.POST.get('employee'),is_active=True)
        d.update(recipient=str(employee)+' — '+employee.residential_address,email=employee.email,position=employee.job_title,department=employee.department,employment_type='Full-time',employment_status='probation',probation='3 months')
    elif kind!='letter': raise PermissionDenied
    else:
        d.pop('terms',None); d['signature_designation']=r.POST.get('signature_designation','both')
        if d['signature_designation'] not in dict(SIGNERS): raise PermissionDenied
        d['watermark']=r.POST.get('watermark')=='on'
    doc=OfficeDocument(owner=r.user,kind=kind,employee=employee,data=d); event(doc,r.user,'created'); doc.save()
    if kind=='letter' and r.POST.get('format') in ('pdf','docx'): return download(r,doc.pk,r.POST['format'])
    return redirect('accounts:document_detail',pk=doc.pk)

@never_cache
def download(r,pk,fmt):
    if not allowed(r.user): raise PermissionDenied
    doc=get_object_or_404(scope(r.user),pk=pk)
    if fmt=='pdf': data=bytes(doc.pdf) if doc.pdf else pdf_bytes(doc); mime='application/pdf'
    elif fmt=='docx' and doc.kind=='letter':
        from docx import Document
        from docx.shared import Mm, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        w=Document(); s=w.sections[0]; s.page_width=Mm(210); s.page_height=Mm(297)
        s.top_margin=Mm(53); s.header_distance=Mm(8)
        p=s.header.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(logo(),width=Mm(20)); p.paragraph_format.space_after=Pt(0)
        for value,font,size,bold in [(doc.data['company'],'Georgia',23,True),(doc.data.get('address',''),'Arial',11,False),(doc.data.get('contact',''),'Arial',11,False)]:
            p=s.header.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after=Pt(2); p.paragraph_format.line_spacing=1
            run=p.add_run(value); run.font.name=font; run.font.size=Pt(size); run.bold=bold; run.font.color.rgb=RGBColor.from_string('10233F')
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        border=OxmlElement('w:pBdr'); bottom=OxmlElement('w:bottom')
        for k,v in [('val','double'),('sz','8'),('space','4'),('color','D4AF37')]: bottom.set(qn('w:'+k),v)
        border.append(bottom); p._p.get_or_add_pPr().append(border)
        s.footer.paragraphs[0].text=doc.data.get('footer','')
        for line in content(doc.data): w.add_paragraph(line)
        designation=dict(SIGNERS).get(doc.data.get('signature_designation','both'))
        if designation:
            if not any(doc.data.get(k) for k in ('recipient','subject','body')):
                p=w.add_paragraph(); p.paragraph_format.space_after=Mm(145)
            w.add_paragraph('For: AMSCEL PROPERTY LIMITED\n\n________________________________\nAuthorised Signature\n'+designation+'\nDate: __________________')
        b=BytesIO(); w.save(b); data=b.getvalue(); mime='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    else: raise PermissionDenied
    response=HttpResponse(data,content_type=mime); response['Content-Disposition']=f'attachment; filename="AMSCEL-{doc.reference}.{fmt}"'; return response

@never_cache
@require_http_methods(['GET','POST'])
def settings_view(r):
    if not executive(r.user): raise PermissionDenied
    if r.method=='POST':
        if not r.user.check_password(r.POST.get('password','')): raise PermissionDenied
        if r.FILES.get('signature'):
            from PIL import Image
            f=r.FILES['signature']
            if f.size>1000000: raise PermissionDenied('Signature too large')
            try:
                im=Image.open(f); im.thumbnail((1000,400)); b=BytesIO(); im.convert('RGBA').save(b,format='PNG')
            except Exception: raise PermissionDenied('Invalid image')
            ExecutiveSignature.objects.update_or_create(user=r.user,defaults={'image':b.getvalue()})
        else:
            DocumentSettings.objects.update_or_create(pk=1,defaults={'data':{k:r.POST.get(k,'')[:12000] for k in BRAND}})
        return redirect('accounts:document_settings')
    return page(r,config=defaults())
