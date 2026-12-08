from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from .models import StaffProfile, OfficeExpense
from properties.models import Property

class Phase24Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('setup_roles',verbosity=0)
        for name,group in [('accountant','Accountant'),('manager','General Manager'),('hr','HR Officer')]:
            u=get_user_model().objects.create_user(name,is_staff=True)
            u.groups.add(Group.objects.get(name=group))
            StaffProfile.objects.filter(user=u).update(must_change_password=False,profile_completed=True)
            setattr(cls,name,u)
        cls.expense=OfficeExpense.objects.create(date=timezone.localdate(),category='Utilities',description='Electricity',amount=1250,recipient='Supplier',payment_method='Cash',recorded_by=cls.accountant)
        Property.objects.create(title='Public land',location='Abuja',price=100,description='Public')
        Property.objects.create(title='Sold land',location='Abuja',price=200,description='Sold',status='sold')
    def test_report_permissions(self):
        url=reverse('accounts:expense_report')
        self.assertEqual(self.client.get(url).status_code,403)
        for user in (self.accountant,self.manager):
            self.client.force_login(user)
            self.assertContains(self.client.get(url),'Electricity')
            self.assertEqual(self.client.get(url,{'format':'xlsx'}).status_code,200)
        self.client.force_login(self.hr)
        self.assertEqual(self.client.get(url,{'format':'pdf'}).status_code,403)
        self.assertEqual(self.client.get(reverse('accounts:expense_receipt',args=[self.expense.pk])).status_code,403)
    def test_manager_cannot_add(self):
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(reverse('admin:accounts_officeexpense_add')).status_code,403)
    def test_chat_public_listings(self):
        response=self.client.post(reverse('amscel_chat'),{'question':'land'})
        self.assertContains(response,'Public land')
        self.assertNotContains(response,'Sold land')
        self.assertNotContains(response,'Electricity')
