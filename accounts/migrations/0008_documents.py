import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion as deletion

class Migration(migrations.Migration):
    dependencies = [('accounts','0007_expenses_chat'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='OfficeDocument', fields=[
            ('id',models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),
            ('reference',models.UUIDField(default=uuid.uuid4,unique=True,editable=False)),
            ('kind',models.CharField(max_length=12)),('status',models.CharField(max_length=12,default='draft')),
            ('data',models.JSONField(default=dict)),('pdf',models.BinaryField(null=True,editable=False)),
            ('history',models.JSONField(default=list)),('created',models.DateTimeField(auto_now_add=True)),
            ('employee',models.ForeignKey(to='accounts.staffprofile',null=True,blank=True,on_delete=deletion.CASCADE)),
            ('owner',models.ForeignKey(to=settings.AUTH_USER_MODEL,null=True,on_delete=deletion.SET_NULL))]),
        migrations.CreateModel(name='DocumentSettings',fields=[('id',models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),('data',models.JSONField(default=dict))]),
        migrations.CreateModel(name='ExecutiveSignature',fields=[('id',models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),('image',models.BinaryField()),('user',models.OneToOneField(to=settings.AUTH_USER_MODEL,on_delete=deletion.CASCADE))]),
    ]
