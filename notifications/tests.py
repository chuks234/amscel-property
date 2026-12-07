from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.db import transaction
from django.test import TestCase, override_settings
from django.urls import reverse

from enquiries.models import Enquiry

from .models import NotificationSetting
from .services import notify_submission


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
class NotificationTests(TestCase):

    def setUp(self):

        self.config = NotificationSetting.get_settings()

        self.config.management_email = "management@example.com"
        self.config.customer_care_email = "care@example.com"
        self.config.hr_email = "hr@example.com"
        self.config.accounts_email = "accounts@example.com"

        self.config.management_enabled = True
        self.config.customer_care_enabled = True
        self.config.hr_enabled = True
        self.config.accounts_enabled = True

        self.config.customer_acknowledgements = True

        self.config.contact_notifications = True
        self.config.inspection_notifications = True
        self.config.investment_notifications = True
        self.config.career_notifications = True
        self.config.review_notifications = True

        self.config.save()

        mail.outbox.clear()

    def send_notification(self, event):

        with self.captureOnCommitCallbacks(execute=True):

            notify_submission(
                event_type=event,
                reference="TEST-000001",
                customer_name="Test Customer",
                customer_email="customer@example.com",
            )

    def recipients(self):

        return sorted(
            recipient
            for email in mail.outbox
            for recipient in email.to
        )

    def test_contact_notification(self):

        self.send_notification("contact")

        self.assertEqual(
            self.recipients(),
            sorted([
                "management@example.com",
                "care@example.com",
                "customer@example.com",
            ])
        )

    def test_inspection_notification(self):

        self.send_notification("inspection")

        self.assertEqual(
            self.recipients(),
            sorted([
                "management@example.com",
                "care@example.com",
                "customer@example.com",
            ])
        )

    def test_investment_notification(self):

        self.send_notification("investment")

        self.assertEqual(
            self.recipients(),
            sorted([
                "management@example.com",
                "care@example.com",
                "accounts@example.com",
                "customer@example.com",
            ])
        )

    def test_career_notification(self):

        self.send_notification("career")

        self.assertEqual(
            self.recipients(),
            sorted([
                "management@example.com",
                "hr@example.com",
                "customer@example.com",
            ])
        )

    def test_review_notification(self):

        self.send_notification("review")

        self.assertEqual(
            self.recipients(),
            sorted([
                "management@example.com",
                "care@example.com",
                "customer@example.com",
            ])
        )

    def test_public_review_without_email(self):

        with self.captureOnCommitCallbacks(execute=True):

            notify_submission(
                event_type="review",
                reference="REV-TEST",
                customer_name="Test Reviewer",
            )

        self.assertEqual(
            self.recipients(),
            sorted([
                "management@example.com",
                "care@example.com",
            ])
        )

    def test_management_disabled(self):

        self.config.management_enabled = False
        self.config.save()

        self.send_notification("contact")

        self.assertNotIn(
            "management@example.com",
            self.recipients()
        )

    def test_customer_care_disabled(self):

        self.config.customer_care_enabled = False
        self.config.save()

        self.send_notification("contact")

        self.assertNotIn(
            "care@example.com",
            self.recipients()
        )

    def test_hr_disabled(self):

        self.config.hr_enabled = False
        self.config.save()

        self.send_notification("career")

        self.assertNotIn(
            "hr@example.com",
            self.recipients()
        )

    def test_accounts_disabled(self):

        self.config.accounts_enabled = False
        self.config.save()

        self.send_notification("investment")

        self.assertNotIn(
            "accounts@example.com",
            self.recipients()
        )

    def test_customer_acknowledgement_disabled(self):

        self.config.customer_acknowledgements = False
        self.config.save()

        self.send_notification("contact")

        self.assertNotIn(
            "customer@example.com",
            self.recipients()
        )

    def test_all_categories_can_be_disabled(self):

        for event in [
            "contact",
            "inspection",
            "investment",
            "career",
            "review",
        ]:

            with self.subTest(event=event):

                setattr(
                    self.config,
                    f"{event}_notifications",
                    False
                )

                self.config.save()

                self.send_notification(event)

                self.assertEqual(
                    len(mail.outbox),
                    0
                )

    def test_duplicate_company_recipients(self):

        self.config.customer_care_email = (
            self.config.management_email.upper()
        )

        self.config.save()

        self.send_notification("contact")

        self.assertEqual(
            len(mail.outbox),
            2
        )

    def test_blank_department_email(self):

        self.config.customer_care_email = ""
        self.config.save()

        self.send_notification("contact")

        self.assertEqual(
            self.recipients(),
            sorted([
                "management@example.com",
                "customer@example.com",
            ])
        )

    def test_invalid_customer_email(self):

        with self.captureOnCommitCallbacks(execute=True):

            notify_submission(
                event_type="contact",
                reference="TEST-INVALID",
                customer_email="invalid-email",
            )

        self.assertEqual(
            len(mail.outbox),
            2
        )

    def test_unknown_event(self):

        self.send_notification("unknown")

        self.assertEqual(
            len(mail.outbox),
            0
        )

    def test_branded_html_email(self):

        self.send_notification("contact")

        for email in mail.outbox:

            self.assertTrue(email.alternatives)

            html, mimetype = email.alternatives[0]

            self.assertEqual(
                mimetype,
                "text/html"
            )

            self.assertIn(
                "AMSCEL",
                html
            )

            self.assertIn(
                "TEST-000001",
                html
            )

    def test_transaction_rollback(self):

        with self.captureOnCommitCallbacks(execute=True):

            try:

                with transaction.atomic():

                    notify_submission(
                        event_type="contact",
                        reference="ROLLBACK-TEST",
                    )

                    raise ValueError("Test rollback")

            except ValueError:

                pass

        self.assertEqual(
            len(mail.outbox),
            0
        )

    def test_contact_form_submission(self):

        with self.captureOnCommitCallbacks(execute=True):

            response = self.client.post(
                reverse("contact"),
                {
                    "name": "Test Customer",
                    "phone": "08000000000",
                    "email": "customer@example.com",
                    "message": "Test enquiry",
                }
            )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Enquiry.objects.filter(
                email="customer@example.com"
            ).exists()
        )

        self.assertEqual(
            len(mail.outbox),
            3
        )

    def test_invalid_contact_form(self):

        with self.captureOnCommitCallbacks(execute=True):

            response = self.client.post(
                reverse("contact"),
                {
                    "name": "",
                    "phone": "",
                    "email": "invalid-email",
                    "message": "",
                }
            )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            Enquiry.objects.count(),
            0
        )

        self.assertEqual(
            len(mail.outbox),
            0
        )

    def test_contact_get_does_not_send_email(self):

        with self.captureOnCommitCallbacks(execute=True):

            response = self.client.get(
                reverse("contact")
            )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            len(mail.outbox),
            0
        )

    @patch(
        "notifications.services.EmailMultiAlternatives.send",
        side_effect=OSError("Simulated email failure")
    )
    def test_email_failure_preserves_submission(
        self,
        mocked_send
    ):

        with self.assertLogs(
            "notifications.services",
            level="ERROR"
        ):

            with self.captureOnCommitCallbacks(execute=True):

                response = self.client.post(
                    reverse("contact"),
                    {
                        "name": "Test Customer",
                        "phone": "08000000000",
                        "email": "customer@example.com",
                        "message": "Email failure test",
                    }
                )

        self.assertEqual(
            response.status_code,
            302
        )

        self.assertTrue(
            Enquiry.objects.filter(
                email="customer@example.com"
            ).exists()
        )

        self.assertTrue(mocked_send.called)

    def test_public_review_form(self):

        with self.captureOnCommitCallbacks(execute=True):

            response = self.client.post(
                reverse("rate_amscel"),
                {
                    "name": "Test Reviewer",
                    "rating": 5,
                    "comment": "Excellent service",
                }
            )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(
            len(mail.outbox),
            2
        )

    def test_registered_customer_review(self):

        User = get_user_model()

        customer = User.objects.create_user(
            username="notification_customer",
            email="customer@example.com",
            password="Test-Password-2026!"
        )

        self.client.force_login(customer)

        with self.captureOnCommitCallbacks(execute=True):

            response = self.client.post(
                reverse("accounts:add_review"),
                {
                    "rating": 5,
                    "comment": "Excellent service",
                }
            )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(
            len(mail.outbox),
            3
        )

    def test_admin_notification_access(self):

        User = get_user_model()

        administrator = User.objects.create_superuser(
            username="notification_admin",
            email="admin@example.com",
            password="Test-Password-2026!"
        )

        self.client.force_login(administrator)

        response = self.client.get(
            reverse(
                "admin:notifications_notificationsetting_changelist"
            )
        )

        self.assertEqual(
            response.status_code,
            200
        )

    def test_customer_cannot_access_settings(self):

        User = get_user_model()

        customer = User.objects.create_user(
            username="ordinary_customer",
            password="Test-Password-2026!"
        )

        self.client.force_login(customer)

        response = self.client.get(
            reverse(
                "admin:notifications_notificationsetting_changelist"
            )
        )

        self.assertEqual(
            response.status_code,
            302
        )

    def test_staff_cannot_manage_notification_settings(self):

        from django.contrib import admin
        from django.test import RequestFactory

        User = get_user_model()

        staff = User.objects.create_user(
            username="notification_staff",
            password="Test-Password-2026!",
            is_staff=True
        )

        request = RequestFactory().get("/admin/")
        request.user = staff

        model_admin = admin.site._registry[
            NotificationSetting
        ]

        self.assertFalse(
            model_admin.has_module_permission(request)
        )

        self.assertFalse(
            model_admin.has_view_permission(request)
        )

        self.assertFalse(
            model_admin.has_add_permission(request)
        )

        self.assertFalse(
            model_admin.has_change_permission(request)
        )

        self.assertFalse(
            model_admin.has_delete_permission(request)
        )