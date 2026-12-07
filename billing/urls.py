from django.urls import path
from . import views
from .razorpay_views import (
    CheckoutView, PaymentVerifyView, WebhookView,
)

app_name = "billing"

urlpatterns = [
    path("", views.PlansView.as_view(), name="plans"),
    path("invoices/", views.InvoicesView.as_view(), name="invoices"),
    path("subscribe/<str:plan_code>/", views.SubscribeView.as_view(), name="subscribe"),
    path("suspended/", views.SubscriptionSuspendedView.as_view(), name="suspended"),
    # Razorpay
    path("checkout/<int:invoice_id>/", CheckoutView.as_view(), name="checkout"),
    path("verify/", PaymentVerifyView.as_view(), name="verify_payment"),
    path("webhook/", WebhookView.as_view(), name="webhook"),
]
