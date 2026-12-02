"""Логика переписки по обращению в поддержку.

Здесь собраны правила: что происходит со статусом и сроком ответа, когда пишет покупатель
и когда отвечает поддержка. Так админка и API не расходятся в правилах.
"""

from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .models import SupportTicket, TicketMessage

MAX_MESSAGES_PER_TICKET = 50  # защита от бесконечной переписки и спама


def reply_deadline():
    return timezone.now() + timedelta(hours=settings.SUPPORT_REPLY_HOURS)


def new_ticket(order, topic, text):
    """Новое обращение: первое сообщение покупателя и срок ответа."""
    ticket = SupportTicket.objects.create(
        order=order, customer=order.customer, topic=topic, message=text, due_at=reply_deadline(),
    )
    TicketMessage.objects.create(ticket=ticket, author=TicketMessage.Author.CUSTOMER, text=text)
    return ticket


def add_customer_message(ticket, text):
    """Покупатель дописывает в своё обращение.

    Закрытое обращение открывается заново, а срок ответа начинается сначала."""
    message = TicketMessage.objects.create(ticket=ticket, author=TicketMessage.Author.CUSTOMER, text=text)
    if ticket.status == SupportTicket.Status.CLOSED:
        ticket.status = SupportTicket.Status.OPEN
        ticket.closed_at = None
    ticket.due_at = reply_deadline()
    ticket.save(update_fields=["status", "closed_at", "due_at"])
    return message


def add_support_message(ticket, text, employee, message=None):
    """Сотрудник поддержки отвечает. Срок ответа снимается, открытое обращение переходит «в работу».

    message можно передать уже созданным объектом (так делает админка), тогда он только сохраняется."""
    if message is None:
        message = TicketMessage(ticket=ticket)
    message.author = TicketMessage.Author.SUPPORT
    message.employee = employee
    message.text = text
    message.save()

    now = timezone.now()
    ticket.staff_reply = text
    ticket.replied_at = now
    ticket.due_at = None
    if ticket.handled_by is None:
        ticket.handled_by = employee
    if ticket.status == SupportTicket.Status.OPEN:
        ticket.status = SupportTicket.Status.IN_PROGRESS
    ticket.save(update_fields=["staff_reply", "replied_at", "due_at", "handled_by", "status"])
    return message
