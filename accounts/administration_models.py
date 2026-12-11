from django.db import models
from django.conf import settings

CATEGORIES = [(x,x) for x in ('Daily activities','Records','Correspondence','Inventory','Assets','Procurement','Suppliers','Maintenance','Visitors','Appointments','Meeting minutes','Reports')]
class AdministrativeRecord(models.Model):
    category = models.CharField(max_length=40, choices=CATEGORIES)
    title = models.CharField(max_length=200)
    details = models.TextField()
    date = models.DateField()
    amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, default='draft')
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    updated = models.DateTimeField(auto_now=True)
    def __str__(self): return self.title

class StaffMeeting(models.Model):
    title = models.CharField(max_length=200)
    starts = models.DateTimeField()
    venue = models.CharField(max_length=250)
    agenda = models.TextField()
    message = models.TextField(blank=True)
    recipients = models.JSONField(default=list)
    delivery = models.JSONField(default=dict)
    status = models.CharField(max_length=20, default='draft')
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    updated = models.DateTimeField(auto_now=True)
    def __str__(self): return self.title
