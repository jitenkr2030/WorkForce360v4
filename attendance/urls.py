from django.urls import path
from . import views
from .biometric_views import (
    BiometricIndexView, BiometricDeviceCreateView,
    BiometricPunchWebhook, SyncDevicesView,
)

app_name = "attendance"

urlpatterns = [
    path("", views.AttendanceIndexView.as_view(), name="index"),
    path("punch/", views.PunchView.as_view(), name="punch"),
    path("biometric/", BiometricIndexView.as_view(), name="biometric"),
    path("biometric/add/", BiometricDeviceCreateView.as_view(), name="biometric_add"),
    path("biometric/sync/", SyncDevicesView.as_view(), name="biometric_sync"),
    path("biometric/punch/", BiometricPunchWebhook.as_view(), name="biometric_webhook"),
]
