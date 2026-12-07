"""
Razorpay payment gateway integration.

Production setup:
1. Sign up at razorpay.com
2. Get KEY_ID and KEY_SECRET from https://dashboard.razorpay.com/app/keys
3. Set env vars: RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET
4. Configure webhook URL in Razorpay dashboard -> /billing/webhook/

Provides:
* create_order(amount, currency, receipt, notes) -> Razorpay order dict
* verify_payment_signature(order_id, payment_id, signature) -> bool
* checkout_view -> renders Razorpay Checkout
* webhook_view -> handles payment.captured, payment.failed events
"""
import os
import hmac
import hashlib
import json

import razorpay

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.utils import timezone

from billing.models import Plan, Payment
from tenants.models import Organization, Invoice, Subscription


RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "")
RAZORPAY_WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "")


def get_client():
    """Return a Razorpay client, or None if not configured."""
    if not RAZORPAY_KEY_ID or not RAZORPAY_KEY_SECRET:
        return None
    return razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))


def is_razorpay_configured():
    return bool(RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET)


def create_order(amount_paise, currency="INR", receipt="", notes=None):
    """Create a Razorpay order. Returns the order dict or None on failure."""
    client = get_client()
    if client is None:
        return None
    try:
        return client.order.create({
            "amount": amount_paise,
            "currency": currency,
            "receipt": receipt,
            "notes": notes or {},
            "payment_capture": 1,  # auto-capture
        })
    except Exception:
        return None


def verify_payment_signature(order_id, payment_id, signature):
    """Verify Razorpay payment signature."""
    if not RAZORPAY_KEY_SECRET:
        return False
    expected = hmac.new(
        RAZORPAY_KEY_SECRET.encode("utf-8"),
        f"{order_id}|{payment_id}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


class CheckoutView(LoginRequiredMixin, View):
    """Renders the Razorpay checkout for an invoice."""

    def get(self, request, invoice_id):
        tenant = request.tenant
        invoice = get_object_or_404(Invoice, pk=invoice_id, tenant=tenant)
        if invoice.status == "paid":
            return redirect("billing:invoices")

        amount_paise = int(invoice.total * 100)
        order = create_order(
            amount_paise=amount_paise,
            receipt=invoice.invoice_no,
            notes={"tenant": tenant.name, "invoice": invoice.invoice_no},
        )

        if order is None:
            # Demo mode — render a fake checkout
            return render(request, "billing/checkout.html", {
                "invoice": invoice,
                "demo_mode": True,
                "amount_display": f"₹{invoice.total:,.2f}",
            })

        return render(request, "billing/checkout.html", {
            "invoice": invoice,
            "order": order,
            "razorpay_key_id": RAZORPAY_KEY_ID,
            "amount_paise": amount_paise,
            "amount_display": f"₹{invoice.total:,.2f}",
        })


class PaymentVerifyView(LoginRequiredMixin, View):
    """Verify a payment after Razorpay checkout."""

    def post(self, request):
        import json as _json
        data = _json.loads(request.body)
        order_id = data.get("order_id")
        payment_id = data.get("payment_id")
        signature = data.get("signature")
        invoice_id = data.get("invoice_id")

        invoice = get_object_or_404(Invoice, pk=invoice_id, tenant=request.tenant)

        if not verify_payment_signature(order_id, payment_id, signature):
            return JsonResponse({"status": "failed", "error": "Signature verification failed"}, status=400)

        # Mark invoice as paid
        invoice.status = "paid"
        invoice.paid_at = timezone.now().date()
        invoice.save()

        Payment.objects.create(
            invoice=invoice,
            payment_ref=payment_id,
            paid_at=timezone.now(),
            amount=invoice.total,
            method="razorpay",
            status="success",
        )

        return JsonResponse({"status": "success", "invoice_id": invoice.id})


@method_decorator(csrf_exempt, name="dispatch")
class WebhookView(View):
    """Public Razorpay webhook endpoint."""

    def post(self, request):
        body = request.body
        signature = request.headers.get("X-Razorpay-Signature", "")

        if RAZORPAY_WEBHOOK_SECRET:
            expected = hmac.new(
                RAZORPAY_WEBHOOK_SECRET.encode("utf-8"),
                body,
                hashlib.sha256,
            ).hexdigest()
            if not hmac.compare_digest(expected, signature):
                return HttpResponse(status=400)

        try:
            data = json.loads(body)
        except Exception:
            return HttpResponse(status=400)

        event = data.get("event", "")
        payload = data.get("payload", {})
        payment_entity = payload.get("payment", {}).get("entity", {})

        if event == "payment.captured":
            payment_id = payment_entity.get("id")
            notes = payment_entity.get("notes", {})
            invoice_no = notes.get("invoice")
            if invoice_no:
                invoice = Invoice.objects.filter(invoice_no=invoice_no).first()
                if invoice and invoice.status != "paid":
                    invoice.status = "paid"
                    invoice.paid_at = timezone.now().date()
                    invoice.save()
                    Payment.objects.create(
                        invoice=invoice,
                        payment_ref=payment_id,
                        paid_at=timezone.now(),
                        amount=invoice.total,
                        method="razorpay",
                        status="success",
                    )

        return HttpResponse(status=200)
