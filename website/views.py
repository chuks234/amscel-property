from django import forms
from django.shortcuts import render, redirect

from offices.models import Office
from properties.models import Property
from enquiries.models import Enquiry
from clients.models import Client

from .forms import CompanyReviewForm
from .models import CompanyReview, CompanyLeadership

from notifications.services import notify_submission


class ContactForm(forms.ModelForm):

    class Meta:
        model = Enquiry
        fields = ["name", "phone", "email", "message"]


def home(request):

    properties = Property.objects.filter(
        is_featured=True,
        status="available"
    )[:6]

    leadership = CompanyLeadership.objects.filter(
        is_active=True
    )

    available_properties = Property.objects.filter(
        status="available"
    ).count()

    available_land = Property.objects.filter(
        property_type="land",
        status="available"
    ).count()

    available_houses = Property.objects.filter(
        property_type="house",
        status="available"
    ).count()

    active_clients = Client.objects.count()

    return render(
        request,
        "website/home.html",
        {
            "properties": properties,
            "leadership": leadership,
            "available_properties": available_properties,
            "available_land": available_land,
            "available_houses": available_houses,
            "active_clients": active_clients,
        }
    )


def about(request):

    return render(request, "website/about.html")


def contact(request):

    if request.method == "POST":

        form = ContactForm(request.POST)

        if form.is_valid():

            enquiry = form.save()

            notify_submission(
                event_type="contact",
                reference=f"ENQ-{enquiry.pk:06d}",
                customer_name=enquiry.name,
                customer_email=enquiry.email,
            )

            return redirect("contact_success")

    else:

        form = ContactForm()

    return render(
        request,
        "website/contact.html",
        {"form": form}
    )


def contact_success(request):

    return render(
        request,
        "website/contact_success.html"
    )


def offices(request):

    offices = Office.objects.filter(
        is_active=True
    )

    return render(
        request,
        "website/offices.html",
        {"offices": offices}
    )


def houses(request):

    properties = Property.objects.filter(
        property_type="house",
        status="available"
    )

    return render(
        request,
        "properties/house_list.html",
        {"properties": properties}
    )


def company_reviews(request):

    reviews = CompanyReview.objects.all()

    return render(
        request,
        "website/company_reviews.html",
        {"reviews": reviews}
    )


def rate_amscel(request):

    if request.method == "POST":

        form = CompanyReviewForm(request.POST)

        if form.is_valid():

            review = form.save()

            notify_submission(
                event_type="review",
                reference=f"REV-{review.pk:06d}",
                customer_name=review.name,
            )

            return redirect("company_reviews")

    else:

        form = CompanyReviewForm()

    return render(
        request,
        "website/rate_amscel.html",
        {"form": form}
    )