from decimal import Decimal
import stripe

from django.conf import settings
from django.http import JsonResponse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from base.models import Order

stripe.api_key = settings.STRIPE_SECRET_KEY
webhook_secret = settings.STRIPE_WEBHOOK_SECRET

FRONTEND_CHECKOUT_SUCCESS_URL = settings.CHECKOUT_SUCCESS_URL
FRONTEND_CHECKOUT_FAILED_URL = settings.CHECKOUT_FAILED_URL
STRIPE_CURRENCY = getattr(settings, "STRIPE_CURRENCY", "usd")


class CreateCheckoutSession(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order_id = request.data.get("orderId")

        if not order_id:
            return Response(
                {"detail": "orderId is required"}, status=status.HTTP_400_BAD_REQUEST
            )

        try:
            order = Order.objects.get(_id=order_id, user=request.user)
        except Order.DoesNotExist:
            return Response(
                {"detail": "Order not found"}, status=status.HTTP_404_NOT_FOUND
            )

        if order.isPaid:
            return Response(
                {"detail": "Order already paid"}, status=status.HTTP_400_BAD_REQUEST
            )

        line_items = self._build_line_items(order, request)
        if not line_items:
            return Response(
                {"detail": "No line items found for Stripe checkout"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        metadata = {
            "order_id": str(order._id),
            "user_id": str(request.user.id),
        }

        try:
            checkout_session = stripe.checkout.Session.create(
                line_items=line_items,
                mode="payment",
                customer_email=request.user.email,
                metadata=metadata,
                payment_intent_data={"metadata": metadata},
                success_url=f"{FRONTEND_CHECKOUT_SUCCESS_URL}?session_id={{CHECKOUT_SESSION_ID}}",
                cancel_url=f"{FRONTEND_CHECKOUT_FAILED_URL}?session_id={{CHECKOUT_SESSION_ID}}",
            )
        except stripe.error.StripeError as exc:
            return Response(
                {"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST
            )

        return Response({"id": checkout_session.id, "url": checkout_session.url})

    def _build_line_items(self, order, request):
        line_items = []
        for item in order.orderitem_set.all():
            if item.price is None or item.qty <= 0:
                continue
            image = item.image or ""
            if image and image.startswith("/"):
                image = request.build_absolute_uri(image)

            line_items.append(
                {
                    "price_data": {
                        "currency": STRIPE_CURRENCY,
                        "product_data": {
                            "name": item.name,
                            "images": [image] if image else [],
                        },
                        "unit_amount": int(Decimal(item.price) * 100),
                    },
                    "quantity": item.qty,
                }
            )

        if order.shippingPrice and Decimal(order.shippingPrice) > 0:
            line_items.append(
                {
                    "price_data": {
                        "currency": STRIPE_CURRENCY,
                        "product_data": {"name": "Shipping"},
                        "unit_amount": int(Decimal(order.shippingPrice) * 100),
                    },
                    "quantity": 1,
                }
            )

        if order.taxPrice and Decimal(order.taxPrice) > 0:
            line_items.append(
                {
                    "price_data": {
                        "currency": STRIPE_CURRENCY,
                        "product_data": {"name": "Tax"},
                        "unit_amount": int(Decimal(order.taxPrice) * 100),
                    },
                    "quantity": 1,
                }
            )

        return line_items


class CheckoutSessionStatus(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        session_id = request.query_params.get("session_id")
        if not session_id:
            return Response(
                {"detail": "session_id query param is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            session = stripe.checkout.Session.retrieve(session_id)
        except stripe.error.StripeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        order_id = session.get("metadata", {}).get("order_id")
        order_data = None
        if order_id:
            try:
                order = Order.objects.get(_id=order_id, user=request.user)
                order_data = {
                    "id": order._id,
                    "totalPrice": str(order.totalPrice),
                    "isPaid": order.isPaid,
                    "paidAt": order.paidAt,
                }
            except Order.DoesNotExist:
                order_data = None

        return Response(
            {
                "session": {
                    "id": session.id,
                    "payment_status": session.payment_status,
                    "status": session.status,
                    "amount_total": session.amount_total,
                    "currency": session.currency,
                },
                "order": order_data,
            }
        )


@method_decorator(csrf_exempt, name="dispatch")
class WebHook(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        payload = request.body
        sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")

        if not sig_header:
            return JsonResponse(
                {"detail": "Missing Stripe signature header"}, status=400
            )

        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, webhook_secret
            )
        except ValueError:
            return JsonResponse({"detail": "Invalid payload"}, status=400)
        except stripe.error.SignatureVerificationError:
            return JsonResponse({"detail": "Invalid signature"}, status=400)

        if event.type == "checkout.session.completed":
            session = event.data.object
            self._mark_order_paid(session.get("metadata", {}))
        elif event.type == "payment_intent.succeeded":
            intent = event.data.object
            self._mark_order_paid(intent.get("metadata", {}))

        return JsonResponse({"success": True})

    def _mark_order_paid(self, metadata):
        order_id = metadata.get("order_id")
        if not order_id:
            return

        try:
            order = Order.objects.get(_id=order_id)
        except Order.DoesNotExist:
            return

        if order.isPaid:
            return

        order.isPaid = True
        order.paidAt = timezone.now()
        order.save()