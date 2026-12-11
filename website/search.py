from django.shortcuts import render
from django.db.models import Q
from django.urls import reverse
from django.template.loader import get_template
from django.utils.html import strip_tags
from properties.models import Property
from website.models import CompanyLeadership
from accounts.models import CompanyReview
from offices.models import Office
from careers.models import CareerPosition
import re

PAGES=[('Home','/','website/home.html','real estate company services'),('About Us','/about/','website/about.html','mission vision leadership CEO'),('Land','/land/','properties/land_list.html','plots'),('Apartments','/houses/','properties/house_list.html','houses residential'),('Investment','/investment/','investment.html','investment opportunities'),('Careers','/career/','career.html','jobs employment'),('Offices','/offices/','website/offices.html','branches address'),('Contact Us','/contact/','website/contact.html','phone email contact'),('Client Reviews','/reviews/','website/company_reviews.html','testimonials'),('Rate AMSCEL','/rate-amscel/','website/rate_amscel.html','feedback'),('Privacy','/privacy/','website/privacy.html','privacy'),('Cookies','/cookies/','website/cookies.html','cookies')]
def search(request):
    q=request.GET.get('q','').strip()[:120]; results=[]
    if q:
        for title,url,template,keywords in PAGES:
            source=get_template(template).template.source
            plain=strip_tags(re.sub(r'{[%{].*?[%}]}',' ',source,flags=re.S))
            if q.casefold() in (title+' '+keywords+' '+plain).casefold(): results.append((title,url,keywords))
        for model,qs,fields,label,url in [
            (Property,Property.objects.filter(status='available'),('title','location','description','property_type','price'),'Property',None),
            (CompanyLeadership,CompanyLeadership.objects.filter(is_active=True),('name','position'),'Leadership','/'),
            (Office,Office.objects.filter(is_active=True),('name','address','city','state','phone','email'),'Office','/offices/'),
            (CareerPosition,CareerPosition.objects.filter(is_active=True),('title','department','description','location','requirements'),'Career','/career/'),
            (CompanyReview,CompanyReview.objects.all(),('comment',),'Client review','/reviews/')]:
            condition=Q()
            for field in fields: condition |= Q(**{field+'__icontains':q})
            for obj in qs.filter(condition)[:30]:
                title=getattr(obj,'title',None) or getattr(obj,'name',None) or label
                results.append((title,url or reverse('property_detail',args=[obj.pk]),label))
    return render(request,'website/search.html',{'q':q,'results':results})
