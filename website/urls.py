from django.urls import path

from . import views

from django.views.generic import TemplateView

urlpatterns = [
    path("privacy/", TemplateView.as_view(template_name="website/privacy.html"), name="privacy_policy"),
    path("cookies/", TemplateView.as_view(template_name="website/cookies.html"), name="cookie_policy"),

    path("", views.home, name="home"),

    path("about/", views.about, name="about"),

    path("contact/", views.contact, name="contact"),

    path("contact/success/", views.contact_success, name="contact_success"),

    path("offices/", views.offices, name="offices"),

    path("houses/", views.houses, name="houses"),

    path(
        "reviews/",
        views.company_reviews,
        name="company_reviews"
    ),

    path(
        "rate-amscel/",
        views.rate_amscel,
        name="rate_amscel"
    ),

]
from .chat import chat
urlpatterns += [path('assistant/',chat,name='amscel_chat')]

from .search import search
urlpatterns += [path('search/',search,name='site_search')]
