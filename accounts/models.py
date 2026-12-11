from decimal import Decimal
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class CompanyReview(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="company_reviews"
    )

    rating = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ]
    )

    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                name="unique_user_company_review"
            )
        ]

    def __str__(self):
        return (
            f"{self.user.username} - "
            f"AMSCEL Property Limited - "
            f"{self.rating}/5"
        )


class StaffProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="staff_profile"
    )

    staff_id = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True
    )

    first_name = models.CharField(max_length=150, blank=True)
    middle_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    department = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)

    phone_number = models.CharField(
        max_length=30,
        blank=True
    )

    residential_address = models.TextField(
        blank=True
    )

    profile_picture = models.ImageField(
        upload_to="staff_profiles/",
        blank=True,
        null=True
    )

    emergency_contact_name = models.CharField(
        max_length=150,
        blank=True
    )

    emergency_contact_phone = models.CharField(
        max_length=30,
        blank=True
    )

    job_title = models.CharField(
        max_length=150,
        blank=True
    )

    employment_date = models.DateField(
        null=True,
        blank=True
    )

    must_change_password = models.BooleanField(
        default=True
    )

    profile_completed = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        verbose_name = "Staff Profile"
        verbose_name_plural = "Staff Profiles"

    def __str__(self):
        full_name = " ".join(
            part for part in [
                self.first_name,
                self.middle_name,
                self.last_name
            ] if part
        )

        if full_name:
            return full_name

        if self.user_id:
            return self.user.get_full_name() or self.user.username

        return self.staff_id or "New employee"


class StaffBankDetails(models.Model):

    staff = models.OneToOneField(
        StaffProfile,
        on_delete=models.PROTECT,
        related_name="bank_details"
    )

    bank_name = models.CharField(max_length=150)

    account_name = models.CharField(max_length=200)

    account_number = models.CharField(max_length=34)

    is_verified = models.BooleanField(default=False)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Staff Bank Details"
        verbose_name_plural = "Staff Bank Details"

    def __str__(self):
        return str(self.staff)


class MonthlyPayroll(models.Model):

    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("submitted", "Submitted for Approval"),
        ("approved", "Approved"),
        ("paid", "Paid"),
    ]

    year = models.PositiveIntegerField(
        validators=[MinValueValidator(2020)]
    )

    month = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(12),
        ]
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft"
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_payrolls"
    )

    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="approved_payrolls",
        null=True,
        blank=True
    )

    approved_at = models.DateTimeField(
        null=True,
        blank=True
    )

    paid_at = models.DateTimeField(
        null=True,
        blank=True
    )

    payment_reference = models.CharField(
        max_length=200,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ["-year", "-month"]

        constraints = [
            models.UniqueConstraint(
                fields=["year", "month"],
                name="unique_monthly_payroll"
            )
        ]

        verbose_name = "Monthly Payroll"
        verbose_name_plural = "Monthly Payrolls"

    def __str__(self):
        return f"Payroll - {self.month:02d}/{self.year}"


class PayrollEntry(models.Model):

    payroll = models.ForeignKey(
        MonthlyPayroll,
        on_delete=models.PROTECT,
        related_name="entries"
    )

    staff = models.ForeignKey(
        StaffProfile,
        on_delete=models.PROTECT,
        related_name="payroll_entries"
    )

    salary = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.00"))
        ]
    )

    allowance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[
            MinValueValidator(Decimal("0.00"))
        ]
    )

    deduction = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[
            MinValueValidator(Decimal("0.00"))
        ]
    )

    employee_name = models.CharField(
        max_length=450,
        blank=True
    )

    bank_name = models.CharField(
        max_length=150,
        blank=True
    )

    account_name = models.CharField(
        max_length=200,
        blank=True
    )

    account_number = models.CharField(
        max_length=34,
        blank=True
    )

    remarks = models.TextField(blank=True)

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    @property
    def net_salary(self):
        if self.salary is None:
            return None

        salary = self.salary

        allowance = (
            self.allowance
            if self.allowance is not None
            else Decimal("0.00")
        )

        deduction = (
            self.deduction
            if self.deduction is not None
            else Decimal("0.00")
        )

        return salary + allowance - deduction

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["payroll", "staff"],
                name="unique_staff_monthly_salary"
            )
        ]

        verbose_name = "Payroll Entry"
        verbose_name_plural = "Payroll Entries"

    def __str__(self):
        return f"{self.staff} - {self.payroll}"


class StaffAssessment(models.Model):

    staff = models.ForeignKey(
        StaffProfile,
        on_delete=models.PROTECT
    )

    assessor = models.ForeignKey(
        "auth.User",
        on_delete=models.PROTECT
    )

    date = models.DateField()

    rating = models.PositiveSmallIntegerField(
        choices=[(i, str(i)) for i in range(1, 6)]
    )

    comments = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )


class SalesLead(models.Model):

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )

    name = models.CharField(max_length=150)

    email = models.EmailField(blank=True)

    phone = models.CharField(max_length=30)

    property = models.ForeignKey(
        "properties.Property",
        on_delete=models.PROTECT
    )

    proposed_price = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(Decimal("0"))
        ]
    )

    status = models.CharField(
        max_length=20,
        choices=[
            ("new", "New"),
            ("followup", "Follow-up"),
            ("inspection", "Inspection arranged"),
            ("submitted", "Submitted for confirmation"),
            ("closed", "Closed"),
        ],
        default="new"
    )

    inspection_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.name


class SalesFollowup(models.Model):

    lead = models.ForeignKey(
        SalesLead,
        on_delete=models.PROTECT,
        related_name="followups"
    )

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )

    notes = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )


class PayrollRecommendation(models.Model):

    payroll = models.ForeignKey(
        MonthlyPayroll,
        on_delete=models.PROTECT
    )

    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )

    fingerprint = models.CharField(
        max_length=64
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )
from .expense_models import OfficeExpense, ChatFAQ

from .document_models import OfficeDocument, DocumentSettings, ExecutiveSignature

from .expense_models import ExpenseAuditArchive

from .administration_models import AdministrativeRecord, StaffMeeting
