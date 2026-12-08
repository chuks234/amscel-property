from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
path(
"register/",
views.register,
name="register"
),


path(
    "login/",
    LoginView.as_view(
        template_name="accounts/login.html"
    ),
    name="login"
),

path(
    "logout/",
    LogoutView.as_view(),
    name="logout"
),

path(
    "dashboard/",
    views.dashboard,
    name="dashboard"
),

path(
    "review/",
    views.add_review,
    name="add_review"
),

path(
    "review/<int:review_id>/delete/",
    views.delete_review,
    name="delete_review"
),


]


from . import staff_views

urlpatterns += [
    path(
        "staff/change-password/",
        staff_views.staff_change_password,
        name="staff_change_password"
    ),
]
urlpatterns += [
    path(
        "staff/profile/",
        staff_views.staff_profile,
        name="staff_profile"
    ),
]

from .staff_reset_urls import urlpatterns as staff_reset_patterns
urlpatterns += staff_reset_patterns

from . import management_views
urlpatterns += [path('staff/management/',management_views.dashboard,name='management_dashboard'),path('staff/payroll/<int:pk>/review/',management_views.review,name='management_review')]

from . import expense_views
urlpatterns += [path('staff/expenses/',expense_views.report,name='expense_report'),path('staff/expenses/receipt/<int:pk>/',expense_views.receipt,name='expense_receipt')]
