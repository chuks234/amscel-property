import re
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from django.db.models import Q
from django.utils import timezone
from accounts.expense_models import ChatFAQ
from properties.models import Property
from offices.models import Office
from careers.models import CareerPosition, CareerSetting
from website.models import CompanyLeadership

def words(text): return set(re.findall(r'\w+',text.lower()))

@never_cache
@require_POST
def chat(request):
    q=request.POST.get('question','').strip()[:500]
    w=words(q)
    def answer(text,links=()): return JsonResponse({'answer':text,'links':[{'label':label,'url':url} for label,url in links]})
    def link(label,name): return (label,reverse(name))
    contact=[link('Contact Customer Care','contact'),('WhatsApp','https://wa.me/2349064117645')]
    if not w: return answer('Please enter a question about AMSCEL.')
    for faq in ChatFAQ.objects.filter(active=True).order_by('pk'):
        if any(words(k) and words(k)<=w for k in faq.keywords.split(',')):
            return answer(faq.answer,contact)
    if w & {'inspection','inspect','viewing','visit'}:
        return answer('Arrange a property inspection using our booking form. Our team will contact you about your request.',[link('Book inspection','book_inspection')])
    if w & {'investment','invest','returns','roi'}:
        return answer('AMSCEL accepts enquiries about investment opportunities. Submit an investment application or contact our team for current terms; returns are not guaranteed by this assistant.',[link('Investment application','investment'),*contact])
    if w & {'career','careers','job','jobs','vacancy','vacancies','employment','recruitment'}:
        if CareerSetting.objects.filter(is_enabled=False).exists(): return answer('Career applications are currently closed.',[link('Careers','career')])
        positions=CareerPosition.objects.filter(is_active=True).filter(Q(application_deadline__isnull=True)|Q(application_deadline__gte=timezone.localdate()))[:10]
        return answer('Current listed vacancies: '+('; '.join(p.title+' — '+p.location for p in positions) or 'No active vacancies listed.'),[link('Careers','career')])
    if w & {'office','offices','address','hours','location','where'} and not w & {'land','house','houses','property','properties'}:
        offices=Office.objects.filter(is_active=True)[:8]
        return answer('\n'.join(f'{o.name}: {o.address}, {o.city}. {o.opening_hours}' for o in offices) or 'Suite 305/306, Rock of Ages Mall, Utako, Abuja, Nigeria.',[link('Our offices','offices'),*contact])
    if w & {'ceo','leadership','director','founder','management','owner'}:
        return answer('\n'.join(f'{p.name} — {p.position}' for p in CompanyLeadership.objects.filter(is_active=True)[:12]) or 'See our company website for leadership information.',[link('About AMSCEL','about')])
    if w & {'land','house','houses','property','properties','price','prices','buy','plot','plots','available','cost'}:
        qs=Property.objects.filter(status='available')
        if 'land' in w or 'plot' in w or 'plots' in w: qs=qs.filter(property_type='land')
        elif w & {'house','houses'}: qs=qs.filter(property_type='house')
        stop={'land','house','houses','property','properties','price','prices','buy','plot','plots','available','cost','what','is','the','a','in','at','do','you','have','any','show','me','for','sale','how','much','can','i','want','to','find','list','of','are','your','please','some','looking','and','with'}
        terms=w-stop
        if terms:
            for term in sorted(terms)[:8]: qs=qs.filter(Q(title__icontains=term)|Q(location__icontains=term))
        rows=list(qs[:8]); links=[(p.title,reverse('property_detail',args=[p.pk])) for p in rows]
        return answer('\n'.join(f'{p.title} — {p.location} — NGN {p.price:,.2f}' for p in rows) or 'No matching available listings found. Browse our listings or contact Customer Care.',links+[link('Land listings','land_list'),link('Houses','houses')])
    if w & {'contact','phone','email','whatsapp','support','human','facebook','instagram'}:
        return answer('Call +234 708 996 6188, WhatsApp +234 906 411 7645 or email amscelproperties@gmail.com.',contact+[('Instagram','https://www.instagram.com/amscelpropertiesltd/'),('Facebook','https://www.facebook.com/share/1EEnFzeh83/')])
    if w & {'register','login','account','password','signup'}: return answer('Register or sign in to your customer account using these links.',[link('Register','accounts:register'),link('Login','accounts:login')])
    if w & {'review','reviews','rating','rate'}: return answer('Read customer reviews or leave a rating.',[link('Reviews','company_reviews'),link('Rate AMSCEL','rate_amscel')])
    if w & {'privacy','cookies','cookie'}: return answer('Read our website privacy and cookie policies.',[link('Privacy','privacy_policy'),link('Cookies','cookie_policy')])
    if w & {'company','amscel','about','mission','vision','services','hello','hi','help'}: return answer('AMSCEL Property Limited provides real estate solutions, land and residential property opportunities, investment enquiries and property inspections.',[link('About us','about'),link('Land','land_list'),link('Houses','houses'),*contact])
    return answer('I do not have a confirmed answer to that question. Please contact our team for accurate information.',contact)
