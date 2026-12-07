import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import NotificationSetting


logger = logging.getLogger(__name__)


EVENTS = {

    "contact": {
        "label": "Customer Enquiry",
        "departments": ["customer_care"],
        "acknowledgement": (
            "Thank you for contacting "
            "AMSCEL PROPERTY LIMITED. "
            "We have received your enquiry. "
            "Our Customer Care team will contact "
            "you as soon as possible."
        ),
    },

    "inspection": {
        "label": "Property Inspection Request",
        "departments": ["customer_care"],
        "acknowledgement": (
            "Thank you for choosing "
            "AMSCEL PROPERTY LIMITED. "
            "We have received your property inspection "
            "request. Our team will contact you to "
            "confirm your inspection appointment."
        ),
    },

    "investment": {
        "label": "Investment Application",
        "departments": ["customer_care", "accounts"],
        "acknowledgement": (
            "Thank you for your interest in investing "
            "with AMSCEL PROPERTY LIMITED. "
            "We have received your application. "
            "Our team will review your submission "
            "and contact you regarding the next steps."
        ),
    },

    "career": {
        "label": "Job Application",
        "departments": ["hr"],
        "acknowledgement": (
            "Thank you for your interest in working "
            "with AMSCEL PROPERTY LIMITED. "
            "We have received your job application. "
            "Our Human Resources department will "
            "review your submission and contact you "
            "if you are shortlisted."
        ),
    },

    "review": {
        "label": "Company Review",
        "departments": ["customer_care"],
        "acknowledgement": (
            "Thank you for sharing your feedback "
            "with AMSCEL PROPERTY LIMITED. "
            "We appreciate your time and value "
            "your opinion."
        ),
    },

}


def valid_email(email):

    email = str(email or "").strip()

    if not email:
        return ""

    try:
        validate_email(email)
    except ValidationError:
        return ""

    return email


def send_safe_email(subject, message, recipient):

    recipient = valid_email(recipient)

    if not recipient:
        return False

    try:

        html_message = render_to_string(
            "notifications/email.html",
            {
                "subject": subject,
                "message": message,
            }
        )

        email = EmailMultiAlternatives(
            subject=subject,
            body=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
        )

        email.attach_alternative(
            html_message,
            "text/html"
        )

        result = email.send(
            fail_silently=False
        )

        return result == 1

    except Exception:

        logger.exception(
            "AMSCEL notification email delivery failed."
        )

        return False

def get_company_recipients(config, departments):

    recipients = {}

    def add_recipient(email):

        email = valid_email(email)

        if email:
            recipients[email.lower()] = email

    if config.management_enabled:

        add_recipient(config.management_email)

    for department in departments:

        enabled = getattr(
            config,
            f"{department}_enabled",
            False
        )

        email = getattr(
            config,
            f"{department}_email",
            ""
        )

        if enabled:

            add_recipient(email)

    return list(recipients.values())


def company_message(label, reference):

    return (
        "Dear AMSCEL Team,\n\n"
        f"A new {label.lower()} has been submitted "
        "through the company website.\n\n"
        f"Submission reference: {reference}\n\n"
        "Please log into the authorised Admin "
        "dashboard to review the submission "
        "and take the appropriate action.\n\n"
        "Kind regards,\n"
        "AMSCEL PROPERTY LIMITED\n"
        "Automated Notification System\n\n"
        "This is an automatically generated email."
    )


def customer_message(event, customer_name, reference):

    customer_name = " ".join(
        str(customer_name or "").split()
    )[:150]

    customer_name = customer_name or "Valued Customer"

    return (
        f"Dear {customer_name},\n\n"
        f"{event['acknowledgement']}\n\n"
        f"Submission reference: {reference}\n\n"
        "For further assistance, please contact us:\n\n"
        "Telephone: +234 708 996 6188\n"
        "WhatsApp: +234 906 411 7645\n"
        "Email: amscelproperties@gmail.com\n\n"
        "Kind regards,\n"
        "AMSCEL PROPERTY LIMITED\n\n"
        "This email acknowledges receipt only. "
        "It does not constitute approval or "
        "confirmation of an appointment."
    )


def deliver_notification(
    event_type,
    reference,
    customer_name="",
    customer_email=""
):

    try:

        event = EVENTS.get(event_type)

        if event is None:
            return

        config = NotificationSetting.get_settings()

        enabled = getattr(
            config,
            f"{event_type}_notifications",
            False
        )

        if not enabled:
            return

        label = event["label"]

        recipients = get_company_recipients(
            config,
            event["departments"]
        )

        for recipient in recipients:

            send_safe_email(
                subject=f"AMSCEL - New {label}",
                message=company_message(
                    label,
                    reference
                ),
                recipient=recipient,
            )

        if config.customer_acknowledgements:

            customer_email = valid_email(
                customer_email
            )

            if customer_email:

                send_safe_email(
                    subject=f"AMSCEL - {label} Received",
                    message=customer_message(
                        event,
                        customer_name,
                        reference
                    ),
                    recipient=customer_email,
                )

    except Exception:

        logger.exception(
            "AMSCEL notification processing failed."
        )


def notify_submission(
    event_type,
    reference,
    customer_name="",
    customer_email=""
):

    transaction.on_commit(
        lambda: deliver_notification(
            event_type=event_type,
            reference=reference,
            customer_name=customer_name,
            customer_email=customer_email,
        ),
        robust=True,
    )