from django.shortcuts import render, redirect

from .forms import CareerApplicationForm

from .models import CareerSetting, CareerPosition

from notifications.services import notify_submission


def career(request):

    setting, created = CareerSetting.objects.get_or_create(
        pk=1,
        defaults={"is_enabled": True}
    )

    positions = CareerPosition.objects.filter(
        is_active=True
    )

    if not setting.is_enabled:

        return render(
            request,
            "career_closed.html",
            {
                "positions": positions
            }
        )

    if request.method == "POST":

        form = CareerApplicationForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            application = form.save()

            notify_submission(
                event_type="career",
                reference=f"JOB-{application.pk:06d}",
                customer_name=application.name,
                customer_email=application.email,
            )

            return redirect("career_success")

    else:

        form = CareerApplicationForm()

    return render(
        request,
        "career.html",
        {
            "form": form,
            "positions": positions,
        }
    )


def career_success(request):

    return render(
        request,
        "career_success.html"
    )

from django.http import FileResponse, Http404
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from .models import CareerApplication

@never_cache
def private_cv(request, pk):
    user = request.user
    if not (user.is_active and user.is_staff and (user.is_superuser or (user.groups.filter(name__in=["HR Officer", "General Manager"]).exists() and user.has_perm("careers.view_careerapplication")))):
        raise PermissionDenied
    obj = get_object_or_404(CareerApplication, pk=pk)
    try:
        handle = obj.cv.open('rb')
    except (FileNotFoundError, ValueError):
        raise Http404
    return FileResponse(handle, as_attachment=True, filename=obj.cv.name.rsplit('/', 1)[-1], content_type='application/octet-stream')
