"""Адрес API: отмена брони покупателем."""
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .cancellation import cancel_order
from .services import ShopError


class CancelOrderView(APIView):
    """POST /api/orders/<секретный код>/cancel/  (покупатель снимает бронь)."""

    # Вход в аккаунт не нужен: секретный код заказа знает только покупатель
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, code):
        try:
            order = cancel_order(code)
        except ShopError as e:
            return Response({"detail": e.message}, status=e.status_code)
        return Response({
            "order_id": order.order_id,
            "status": order.status,
            "detail": "Бронь отменена, книги снова доступны для покупки.",
        })