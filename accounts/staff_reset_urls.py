from django.urls import path
from django.contrib.auth.views import PasswordResetDoneView, PasswordResetCompleteView
from .staff_reset import StaffResetView, StaffResetConfirmView

urlpatterns = [
    path('staff/reset-password/', StaffResetView.as_view(), name='staff_reset'),
    path('staff/reset-password/sent/', PasswordResetDoneView.as_view(template_name='accounts/staff_reset_done.html'), name='staff_reset_done'),
    path('staff/reset-password/<uidb64>/<token>/', StaffResetConfirmView.as_view(), name='staff_reset_confirm'),
    path('staff/reset-password/complete/', PasswordResetCompleteView.as_view(template_name='accounts/staff_reset_complete.html'), name='staff_reset_complete'),
]
