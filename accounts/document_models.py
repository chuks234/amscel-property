import uuid
from django.db import models
from django.conf import settings

class OfficeDocument(models.Model):
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    employee = models.ForeignKey('accounts.StaffProfile', null=True, blank=True, on_delete=models.CASCADE)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    kind = models.CharField(max_length=12)
    status = models.CharField(max_length=12, default='draft')
    data = models.JSONField(default=dict)
    pdf = models.BinaryField(null=True, editable=False)
    history = models.JSONField(default=list)
    created = models.DateTimeField(auto_now_add=True)

class DocumentSettings(models.Model):
    data = models.JSONField(default=dict)

class ExecutiveSignature(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    image = models.BinaryField()
