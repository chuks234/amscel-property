from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.urls import reverse
from .models import StaffProfile, SalesLead
from properties.models import Property

class ManagementSalesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('setup_roles',verbosity=0)
        for name,group in [('sales1','Sales Officer'),('sales2','Sales Officer'),('manager','General Manager'),('hr','HR Officer')]:
            u=get_user_model().objects.create_user(name,password='Test-password-1234',is_staff=True)
            u.groups.add(Group.objects.get(name=group))
            StaffProfile.objects.filter(user=u).update(must_change_password=False,profile_completed=True)
            setattr(cls,name,u)
        p=Property.objects.create(title='Test land',location='Abuja',price=100,description='Test')
        cls.lead=SalesLead.objects.create(owner=cls.sales2,name='Private lead',phone='123',property=p)
    def test_sales_isolation(self):
        self.client.force_login(self.sales1)
        self.assertNotContains(self.client.get(reverse('admin:accounts_saleslead_changelist')),'Private lead')
        self.assertNotEqual(self.client.get(reverse('admin:accounts_saleslead_change',args=[self.lead.pk])).status_code,200)
        self.assertEqual(self.client.post(reverse('accounts:management_review',args=[1]),{'action':'recommend'}).status_code,403)
    def test_manager_dashboard(self):
        self.client.force_login(self.manager)
        self.assertContains(self.client.get(reverse('accounts:management_dashboard')),'Payroll review')
        self.assertContains(self.client.get(reverse('admin:accounts_saleslead_changelist')),'Private lead')
        self.assertEqual(self.client.get(reverse('admin:auth_user_changelist')).status_code,403)
    def test_hr_denied(self):
        self.client.force_login(self.hr)
        self.assertEqual(self.client.get(reverse('accounts:management_dashboard')).status_code,403)
