from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.db import transaction


class Command(BaseCommand):
    help = "Create AMSCEL staff roles and permissions"

    @transaction.atomic
    def handle(self, *args, **options):

        roles = {
            "HR Officer": {
                "careers.careerposition": [
                    "view", "add", "change", "delete"
                ],
                "careers.careerapplication": [
                    "view", "delete"
                ],
                "careers.careersetting": [
                    "view", "add", "change"
                ],
            },

            "IT Officer": {
                "properties.property": [
                    "view", "add", "change"
                ],
                "properties.propertyimage": [
                    "view", "add", "change"
                ],
                "properties.propertyvideo": [
                    "view", "add", "change"
                ],
                "website.companyleadership": [
                    "view", "add", "change"
                ],
                "offices.office": [
                    "view", "add", "change"
                ],
            },

            "Accountant": {
                "investments.investmentapplication": [
                    "view", "add", "change"
                ],
                "clients.client": [
                    "view", "add", "change"
                ],
                "clients.clientpayment": [
                    "view", "add", "change"
                ],
            },

            "Customer Care": {
                "enquiries.enquiry": [
                    "view"
                ],
                "inspections.inspection": [
                    "view"
                ],
                "investments.investmentapplication": [
                    "view"
                ],
                "accounts.companyreview": [
                    "view"
                ],
                "website.companyreview": [
                    "view"
                ],
            },
        }

        roles["General Manager"] = {
            key: ["view"] for role in roles.values() for key in role
        }
        for key in ("properties.property", "properties.propertyimage", "properties.propertyvideo", "careers.careerposition", "careers.careersetting", "offices.office"):
            roles["General Manager"][key] = ["view", "add", "change"]
        roles["General Manager"]["accounts.saleslead"] = ["view"]
        roles["Sales Officer"] = {"accounts.saleslead": ["view", "add", "change"], "properties.property": ["view"]}
        roles["Accountant"]["accounts.officeexpense"] = ["view", "add", "change"]
        roles["General Manager"]["accounts.officeexpense"] = ["view", "add", "change"]
        roles["Customer Care"]["accounts.chatfaq"] = ["view", "add", "change"]
        for key in ("properties.property", "properties.propertyimage", "properties.propertyvideo", "website.companyleadership", "offices.office", "careers.careerposition", "careers.careerapplication", "enquiries.enquiry", "inspections.inspection", "website.companyreview", "accounts.companyreview", "accounts.chatfaq", "accounts.saleslead", "accounts.salesfollowup"):
            roles["General Manager"][key] = ["view", "add", "change", "delete"]
        roles["General Manager"]["auth.user"] = ["view", "add", "change"]
        for name in ("HR Officer", "General Manager", "Accountant"):
            roles[name]["accounts.officedocument"] = ["view"]
        roles["Admin Officer"] = {"accounts.officedocument": ["view"], "accounts.administrativerecord": ["view"]}
        roles["General Manager"]["accounts.administrativerecord"] = ["view"]
        for role_name, models in roles.items():

            group, created = Group.objects.get_or_create(
                name=role_name
            )

            permissions = []

            for model_path, actions in models.items():

                app_label, model_name = model_path.split(".")

                for action in actions:

                    permission = Permission.objects.get(
                        content_type__app_label=app_label,
                        content_type__model=model_name,
                        codename=f"{action}_{model_name}",
                    )

                    permissions.append(permission)

            group.permissions.set(permissions)

            self.stdout.write(
                self.style.SUCCESS(
                    f"{role_name}: "
                    f"{len(permissions)} permissions assigned."
                )
            )

        self.stdout.write(
            self.style.SUCCESS(
                "AMSCEL staff roles configured successfully."
            )
        )