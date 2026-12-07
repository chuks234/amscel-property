from django.urls import path

from . import views


urlpatterns = [
    path("private-cv/<int:pk>/", views.private_cv, name="private_cv"),

    path(
        "",
        views.career,
        name="career"
    ),

    path(
        "success/",
        views.career_success,
        name="career_success"
    ),

]