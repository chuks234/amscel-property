from .models import StaffProfile

def executive(user):
    return user.is_authenticated and user.is_active and user.is_staff and (user.is_superuser or (list(user.groups.values_list("name", flat=True)) == ["General Manager"] and not user.user_permissions.exists() and StaffProfile.objects.filter(user=user,is_active=True).exists()))
