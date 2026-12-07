from django.db import models


class NotificationSetting(models.Model):

    management_email = models.EmailField(
        default="amscelproperties@gmail.com"
    )

    customer_care_email = models.EmailField(
        blank=True
    )

    hr_email = models.EmailField(
        blank=True,
        verbose_name="HR email"
    )

    accounts_email = models.EmailField(
        blank=True
    )

    management_enabled = models.BooleanField(
        default=True,
        verbose_name="Management notifications"
    )

    customer_care_enabled = models.BooleanField(
        default=True,
        verbose_name="Customer Care notifications"
    )

    hr_enabled = models.BooleanField(
        default=True,
        verbose_name="HR notifications"
    )

    accounts_enabled = models.BooleanField(
        default=True,
        verbose_name="Accounts notifications"
    )

    customer_acknowledgements = models.BooleanField(
        default=True
    )

    contact_notifications = models.BooleanField(
        default=True
    )

    inspection_notifications = models.BooleanField(
        default=True
    )

    investment_notifications = models.BooleanField(
        default=True
    )

    career_notifications = models.BooleanField(
        default=True
    )

    review_notifications = models.BooleanField(
        default=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def save(self, *args, **kwargs):

        self.pk = 1

        super().save(*args, **kwargs)

    @classmethod
    def get_settings(cls):

        settings, created = cls.objects.get_or_create(
            pk=1
        )

        return settings

    def __str__(self):

        return "AMSCEL Email Notification Settings"

    class Meta:

        verbose_name = "Email Notification Settings"

        verbose_name_plural = "Email Notification Settings"

        constraints = [
            models.CheckConstraint(
                condition=models.Q(id=1),
                name="single_notification_settings"
            )
        ]