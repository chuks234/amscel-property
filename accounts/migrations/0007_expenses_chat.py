import uuid
import decimal
import accounts.expense_models
import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('accounts','0006_management_sales'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='OfficeExpense',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('reference',models.UUIDField(default=uuid.uuid4,unique=True,editable=False)),
            ('date',models.DateField(default=django.utils.timezone.localdate)),
            ('category',models.CharField(max_length=30,choices=[(x,x) for x in ('Office rent','Utilities','Transportation','Marketing','Office supplies','Maintenance','Professional services','Recruitment','Staff welfare','Other expenses')])),
            ('description',models.TextField()),
            ('amount',models.DecimalField(max_digits=15,decimal_places=2,validators=[django.core.validators.MinValueValidator(decimal.Decimal('0.01'))])),
            ('recipient',models.CharField(max_length=200)),
            ('payment_method',models.CharField(max_length=30,choices=[(x,x) for x in ('Bank transfer','Cash','Card','Other')])),
            ('payment_reference',models.CharField(max_length=200,blank=True)),
            ('receipt',models.FileField(storage=accounts.expense_models.ReceiptStorage(),upload_to='receipts/',blank=True,validators=[django.core.validators.FileExtensionValidator(['pdf','jpg','jpeg','png']),accounts.expense_models.validate_receipt])),
            ('recorded_by',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),
            ('created_at',models.DateTimeField(auto_now_add=True)),('updated_at',models.DateTimeField(auto_now=True))],options={'ordering':['-date','-pk'],'constraints':[models.CheckConstraint(condition=models.Q(amount__gt=0),name='expense_positive_amount')]}),
        migrations.CreateModel(name='ChatFAQ',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('question',models.CharField(max_length=250)),('keywords',models.CharField(max_length=300,help_text='Comma-separated phrases')),('answer',models.TextField(max_length=3000)),('active',models.BooleanField(default=True))])]
