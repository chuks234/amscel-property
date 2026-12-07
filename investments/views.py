from django.shortcuts import render, redirect

from .forms import InvestmentApplicationForm

from notifications.services import notify_submission


def investment(request):

    if request.method == "POST":

        form = InvestmentApplicationForm(request.POST)

        if form.is_valid():

            application = form.save()

            notify_submission(
                event_type="investment",
                reference=f"INV-{application.pk:06d}",
                customer_name=application.name,
                customer_email=application.email,
            )

            return redirect("investment_success")

    else:

        form = InvestmentApplicationForm()

    return render(
        request,
        "investment.html",
        {"form": form}
    )


def investment_success(request):

    return render(
        request,
        "investment_success.html"
    )