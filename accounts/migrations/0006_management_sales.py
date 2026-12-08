from django.db import migrations, models
from django.conf import settings
import django.db.models.deletion as d
from django.core.validators import MinValueValidator
from decimal import Decimal

class Migration(migrations.Migration):
    dependencies = [('accounts','0005_staffassessment'),('properties','0004_alter_propertyimage_image_alter_propertyvideo_video'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='SalesLead', fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('name',models.CharField(max_length=150)),('email',models.EmailField(blank=True,max_length=254)),('phone',models.CharField(max_length=30)),('proposed_price',models.DecimalField(max_digits=15,decimal_places=2,null=True,blank=True,validators=[MinValueValidator(Decimal('0'))])),('status',models.CharField(max_length=20,choices=[('new','New'),('followup','Follow-up'),('inspection','Inspection arranged'),('submitted','Submitted for confirmation'),('closed','Closed')],default='new')),('inspection_at',models.DateTimeField(null=True,blank=True)),('created_at',models.DateTimeField(auto_now_add=True)),('owner',models.ForeignKey(on_delete=d.PROTECT,to=settings.AUTH_USER_MODEL)),('property',models.ForeignKey(on_delete=d.PROTECT,to='properties.property'))]),
        migrations.CreateModel(name='SalesFollowup', fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('notes',models.TextField()),('created_at',models.DateTimeField(auto_now_add=True)),('lead',models.ForeignKey(on_delete=d.PROTECT,related_name='followups',to='accounts.saleslead')),('author',models.ForeignKey(on_delete=d.PROTECT,to=settings.AUTH_USER_MODEL))]),
        migrations.CreateModel(name='PayrollRecommendation', fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('fingerprint',models.CharField(max_length=64)),('created_at',models.DateTimeField(auto_now_add=True)),('payroll',models.ForeignKey(on_delete=d.PROTECT,to='accounts.monthlypayroll')),('reviewer',models.ForeignKey(on_delete=d.PROTECT,to=settings.AUTH_USER_MODEL))]),
    ]
