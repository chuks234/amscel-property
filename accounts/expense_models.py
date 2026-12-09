from decimal import Decimal
from uuid import uuid4
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.core.validators import MinValueValidator, FileExtensionValidator
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.deconstruct import deconstructible

@deconstructible
class ReceiptStorage(FileSystemStorage):
    def __init__(self):
        super().__init__(location=settings.BASE_DIR / 'private_uploads' / 'expenses')
    def url(self, name):
        raise ValueError('Private receipt')

def validate_receipt(file):
    if file.size > 5 * 1024 * 1024:
        raise ValidationError('Receipt must be at most 5 MB.')
    header = file.read(12)
    file.seek(0)
    if not (header.startswith(b'%PDF-') or header.startswith(b'\xff\xd8\xff') or header.startswith(b'\x89PNG\r\n\x1a\n')):
        raise ValidationError('Upload a PDF, JPEG or PNG receipt.')

class OfficeExpense(models.Model):
    reference = models.UUIDField(default=uuid4, unique=True, editable=False)
    date = models.DateField(default=timezone.localdate)
    category = models.CharField(max_length=30, choices=[(x,x) for x in ('Office rent','Utilities','Transportation','Marketing','Office supplies','Maintenance','Professional services','Recruitment','Staff welfare','Other expenses')])
    description = models.TextField()
    amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    recipient = models.CharField(max_length=200)
    payment_method = models.CharField(max_length=30, choices=[(x,x) for x in ('Bank transfer','Cash','Card','Other')])
    payment_reference = models.CharField(max_length=200, blank=True)
    receipt = models.FileField(storage=ReceiptStorage(), upload_to='receipts/', blank=True, validators=[FileExtensionValidator(['pdf','jpg','jpeg','png']),validate_receipt])
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ['-date','-pk']
        constraints = [models.CheckConstraint(condition=models.Q(amount__gt=0),name='expense_positive_amount')]
    def clean(self):
        if self.date and self.date > timezone.localdate():
            raise ValidationError({'date':'Expense date cannot be in the future.'})
    def __str__(self):
        return f'{self.category} — {self.date} — {self.amount}'

class ChatFAQ(models.Model):
    question = models.CharField(max_length=250)
    keywords = models.CharField(max_length=300, help_text='Comma-separated phrases')
    answer = models.TextField(max_length=3000)
    active = models.BooleanField(default=True)
    def __str__(self):
        return self.question


class ExpenseAuditArchive(models.Model):
    log = models.OneToOneField('admin.LogEntry', on_delete=models.PROTECT)
    archived_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    archived_at = models.DateTimeField(auto_now_add=True)
