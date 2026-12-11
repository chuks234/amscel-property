from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save, m2m_changed
from django.dispatch import receiver

from .models import StaffProfile


STAFF_ROLES = {
    "Admin Officer": "Administration",
    "General Manager": "Management",
    "Sales Officer": "Sales",
    "HR Officer": "Human Resources",
    "IT Officer": "Information Technology",
    "Accountant": "Accounts",
    "Customer Care": "Customer Care",
}


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_staff_profile(sender, instance, **kwargs):

    if kwargs.get("raw"):
        return

    if instance.is_staff and not instance.is_superuser:

        StaffProfile.objects.get_or_create(
            user=instance,
            defaults={
                "first_name": instance.first_name,
                "last_name": instance.last_name,
                "email": instance.email,
            }
        )


@receiver(post_save, sender=StaffProfile)
def generate_staff_id(sender, instance, **kwargs):

    if kwargs.get("raw"):
        return

    if not instance.staff_id:

        staff_id = (
            f"AMSCEL-EMP-{instance.pk:05d}"
        )

        StaffProfile.objects.filter(
            pk=instance.pk
        ).update(
            staff_id=staff_id
        )

        instance.staff_id = staff_id


def sync_staff_department(user):

    if not user.is_staff or user.is_superuser:
        return

    profile, created = StaffProfile.objects.get_or_create(
        user=user
    )

    roles = list(
        user.groups.filter(
            name__in=STAFF_ROLES.keys()
        ).values_list(
            "name", flat=True
        )
    )

    if len(roles) == 1:

        department = STAFF_ROLES[roles[0]]

    else:

        department = ""

    StaffProfile.objects.filter(
        pk=profile.pk
    ).update(
        department=department
    )


@receiver(
    m2m_changed,
    sender=get_user_model().groups.through
)
def update_staff_department(
    sender, instance, action, reverse,
    model, pk_set, **kwargs
):

    if action not in (
        "post_add",
        "post_remove",
        "post_clear",
    ):
        return

    if reverse:

        users = get_user_model().objects.filter(
            is_staff=True,
            is_superuser=False
        )

        for user in users:

            sync_staff_department(user)

    else:

        sync_staff_department(instance)