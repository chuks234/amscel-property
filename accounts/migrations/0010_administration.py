from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('accounts','0009_expense_audit_archive'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='AdministrativeRecord', fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('category',models.CharField(max_length=40,choices=[(x,x) for x in ('Daily activities','Records','Correspondence','Inventory','Assets','Procurement','Suppliers','Maintenance','Visitors','Appointments','Meeting minutes','Reports')])),('title',models.CharField(max_length=200)),('details',models.TextField()),('date',models.DateField()),('amount',models.DecimalField(max_digits=14,decimal_places=2,null=True,blank=True)),('status',models.CharField(max_length=20,default='draft')),('updated',models.DateTimeField(auto_now=True)),('owner',models.ForeignKey(null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL))]),
        migrations.CreateModel(name='StaffMeeting', fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('title',models.CharField(max_length=200)),('starts',models.DateTimeField()),('venue',models.CharField(max_length=250)),('agenda',models.TextField()),('message',models.TextField(blank=True)),('recipients',models.JSONField(default=list)),('delivery',models.JSONField(default=dict)),('status',models.CharField(max_length=20,default='draft')),('updated',models.DateTimeField(auto_now=True)),('owner',models.ForeignKey(null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL))]),
    ]
