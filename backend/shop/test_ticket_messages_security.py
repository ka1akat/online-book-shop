"""Тесты недели: переписка по обращению, срок ответа, журнал действий, блокировка входа,
отзыв токенов и сброс пароля."""

import re
import uuid
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail, signing
from django.core.cache import cache
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import AuditLog, Customer, Employee, Order, Payment, SupportTicket, TicketMessage
from .test_helpers import make_address
from .tickets import MAX_MESSAGES_PER_TICKET, add_customer_message, add_support_message, new_ticket
from .views import TOKEN_SALT, make_token

User = get_user_model()
FAST_HASH = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # быстрее для тестов, где много входов
GOOD = "My parcel has not arrived yet, please check the delivery."
FOLLOW_UP = "It has been a week now, any news about my order?"


def make_order(customer):
    return Order.objects.create(
        customer=customer, address=make_address(customer), status="paid", reserved_until=timezone.now() + timedelta(minutes=15)
    )


class BaseCase(APITestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.aidar = Customer.objects.create(full_name="Aidar Nurlanov", email="aidar@example.com")
        self.dana = Customer.objects.create(full_name="Dana Sarsen", email="dana@example.com")
        self.aidar_order = make_order(self.aidar)
        self.dana_order = make_order(self.dana)

    def login_as(self, role):
        user = User.objects.create_user(f"{role}_user", password="x", is_staff=True)
        Employee.objects.create(user=user, role=role)
        self.client.force_login(user)
        return user

    def url(self, order, ticket, suffix="messages/"):
        return f"/api/orders/{order.public_code}/tickets/{ticket.pk}/{suffix}"


# ---------------------------------------------------------------- переписка (API покупателя)

class ConversationApiTests(BaseCase):
    def test_new_ticket_gets_first_message_and_deadline(self):
        r = self.client.post("/api/support/", {
            "order_code": str(self.aidar_order.public_code), "topic": "delivery", "message": GOOD}, format="json")
        self.assertEqual(r.status_code, 201)
        ticket = SupportTicket.objects.get()
        first = ticket.messages.get()
        self.assertEqual((first.author, first.text), ("customer", GOOD))
        self.assertAlmostEqual(
            ticket.due_at.timestamp(), (timezone.now() + timedelta(hours=24)).timestamp(), delta=120)

    def test_customer_can_add_a_message_by_order_code(self):
        ticket = new_ticket(self.aidar_order, "delivery", GOOD)
        add_support_message(ticket, "We are checking it.", employee=None)
        r = self.client.post(self.url(self.aidar_order, ticket), {"message": FOLLOW_UP}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual([m["author"] for m in r.data["messages"]], ["customer", "support", "customer"])
        self.assertEqual(r.data["messages"][-1]["text"], FOLLOW_UP)
        ticket.refresh_from_db()
        self.assertIsNotNone(ticket.due_at)  # снова ждёт ответа: срок начался заново

    def test_message_to_a_closed_ticket_reopens_it(self):
        ticket = new_ticket(self.aidar_order, "refund", GOOD)
        ticket.status, ticket.closed_at = "closed", timezone.now()
        ticket.save()
        self.client.post(self.url(self.aidar_order, ticket), {"message": FOLLOW_UP}, format="json")
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, "open")
        self.assertIsNone(ticket.closed_at)

    def test_cannot_write_into_someone_elses_ticket(self):
        dana_ticket = new_ticket(self.dana_order, "delivery", GOOD)
        # код чужого заказа + чужое обращение, свой код + чужое обращение, выдуманный код, номер заказа
        for order_part in (self.aidar_order.public_code, uuid.uuid4()):
            r = self.client.post(f"/api/orders/{order_part}/tickets/{dana_ticket.pk}/messages/",
                                 {"message": FOLLOW_UP}, format="json")
            self.assertEqual(r.status_code, 404)
        r = self.client.post(f"/api/orders/{self.dana_order.order_id}/tickets/{dana_ticket.pk}/messages/",
                             {"message": FOLLOW_UP}, format="json")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(dana_ticket.messages.count(), 1)

    def test_follow_up_text_is_checked_like_a_new_request(self):
        ticket = new_ticket(self.aidar_order, "delivery", GOOD)
        for text in ("", "help me", "ты идиот, где мой заказ", "see https://spam.example.com now",
                     "buy buy buy buy buy buy now"):
            r = self.client.post(self.url(self.aidar_order, ticket), {"message": text}, format="json")
            self.assertEqual(r.status_code, 400, text)
        self.assertEqual(ticket.messages.count(), 1)

    def test_conversation_has_a_message_limit(self):
        ticket = new_ticket(self.aidar_order, "delivery", GOOD)
        for _ in range(MAX_MESSAGES_PER_TICKET - 1):
            add_customer_message(ticket, FOLLOW_UP)
        r = self.client.post(self.url(self.aidar_order, ticket), {"message": FOLLOW_UP}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(ticket.messages.count(), MAX_MESSAGES_PER_TICKET)

    def test_customer_sees_thread_but_not_staff_details_or_deadline(self):
        ticket = new_ticket(self.aidar_order, "delivery", GOOD)
        employee = Employee.objects.create(user=User.objects.create_user("sup", password="x"), role="support")
        add_support_message(ticket, "Hello, we are on it.", employee)
        r = self.client.get(f"/api/orders/{self.aidar_order.public_code}/tickets/")
        self.assertEqual(r.status_code, 200)
        data = r.data[0]
        self.assertEqual([m["author"] for m in data["messages"]], ["customer", "support"])
        self.assertEqual(data["staff_reply"], "Hello, we are on it.")  # последний ответ, как раньше
        self.assertNotIn("due_at", data)
        self.assertNotIn("handled_by", data)
        for message in data["messages"]:
            self.assertNotIn("employee", message)

    def test_support_reply_removes_deadline_and_takes_ticket_in_work(self):
        ticket = new_ticket(self.aidar_order, "delivery", GOOD)
        employee = Employee.objects.create(user=User.objects.create_user("sup", password="x"), role="support")
        add_support_message(ticket, "On it.", employee)
        ticket.refresh_from_db()
        self.assertIsNone(ticket.due_at)
        self.assertEqual((ticket.status, ticket.handled_by), ("in_progress", employee))
        self.assertIsNotNone(ticket.replied_at)


# ---------------------------------------------------------------- админка: ответы, фильтры, журнал

class SupportAdminTests(BaseCase):
    def setUp(self):
        super().setUp()
        self.ticket = new_ticket(self.aidar_order, "refund", GOOD)

    def reply(self, text="We have refunded the money.", status=None):
        """Отправляет форму обращения так, как её отправляет админка: статус + блок «Ticket messages»."""
        existing = list(self.ticket.messages.all())
        n = len(existing)
        data = {
            "status": status or self.ticket.status,
            "messages-TOTAL_FORMS": str(n + 1), "messages-INITIAL_FORMS": str(n),
            "messages-MIN_NUM_FORMS": "0", "messages-MAX_NUM_FORMS": "1000",
            f"messages-{n}-text": text,
        }
        for i, message in enumerate(existing):
            data[f"messages-{i}-message_id"] = message.pk
            data[f"messages-{i}-ticket"] = self.ticket.pk
            data[f"messages-{i}-text"] = message.text
        return self.client.post(f"/admin/shop/supportticket/{self.ticket.pk}/change/", data)

    def test_support_writes_a_reply_in_the_conversation(self):
        user = self.login_as("support")
        response = self.reply()
        self.assertEqual(response.status_code, 302)
        self.ticket.refresh_from_db()
        last = self.ticket.messages.last()
        self.assertEqual((last.author, last.text, last.employee.user), ("support", "We have refunded the money.", user))
        self.assertEqual(self.ticket.status, "in_progress")
        self.assertIsNone(self.ticket.due_at)
        self.assertEqual(self.ticket.staff_reply, "We have refunded the money.")
        entry = AuditLog.objects.get(action="ticket_reply")
        self.assertEqual((entry.actor, entry.object_id), (user.username, str(self.ticket.pk)))
        self.assertNotIn("refunded", entry.details)  # текст сообщения в журнал не попадает

    def test_support_can_reply_and_close_in_one_save(self):
        self.login_as("support")
        self.assertEqual(self.reply("Done, closing.", status="closed").status_code, 302)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, "closed")  # ответ не переоткрывает закрытое
        self.assertTrue(AuditLog.objects.filter(action="ticket_closed").exists())
        self.assertTrue(AuditLog.objects.filter(action="ticket_reply").exists())

    def test_old_messages_cannot_be_edited(self):
        self.login_as("support")
        first = self.ticket.messages.get()
        existing_before = first.text
        data = {
            "status": "open",
            "messages-TOTAL_FORMS": "1", "messages-INITIAL_FORMS": "1",
            "messages-MIN_NUM_FORMS": "0", "messages-MAX_NUM_FORMS": "1000",
            "messages-0-message_id": first.pk, "messages-0-ticket": self.ticket.pk,
            "messages-0-text": "I rewrote the customer's words",
        }
        self.client.post(f"/admin/shop/supportticket/{self.ticket.pk}/change/", data)
        first.refresh_from_db()
        self.assertEqual(first.text, existing_before)

    def test_manager_finance_and_warehouse_cannot_reply(self):
        for role in ("manager", "finance", "warehouse"):
            self.login_as(role)
            self.assertEqual(self.reply().status_code, 403, role)
        self.assertEqual(self.ticket.messages.count(), 1)

    def test_ticket_page_shows_conversation_and_reply_box_only_to_support(self):
        add_support_message(self.ticket, "We are checking your refund.", employee=None)
        self.login_as("support")
        page = self.client.get(f"/admin/shop/supportticket/{self.ticket.pk}/change/")
        self.assertContains(page, "We are checking your refund.")
        self.assertContains(page, 'name="messages-2-text"')  # поле для нового ответа после двух сообщений
        self.login_as("manager")
        page = self.client.get(f"/admin/shop/supportticket/{self.ticket.pk}/change/")
        self.assertContains(page, "We are checking your refund.")  # менеджер читает
        self.assertNotContains(page, 'name="messages-2-text"')  # но писать не может

    def test_list_shows_message_preview(self):
        self.login_as("support")
        r = self.client.get("/admin/shop/supportticket/")
        self.assertContains(r, "My parcel has not arrived yet")

    def make_tickets(self):
        """A: ждёт ответа и просрочено. B: поддержка ответила. C: закрыто, срок прошёл."""
        past = timezone.now() - timedelta(hours=1)
        a = self.ticket
        SupportTicket.objects.filter(pk=a.pk).update(due_at=past)
        b = new_ticket(self.dana_order, "delivery", GOOD)
        add_support_message(b, "Answer", employee=None)
        c = new_ticket(self.dana_order, "other", GOOD)
        SupportTicket.objects.filter(pk=c.pk).update(status="closed", due_at=past)
        return a, b, c

    def ids(self, query):
        response = self.client.get(f"/admin/shop/supportticket/{query}")
        self.assertEqual(response.status_code, 200)
        return {t.pk for t in response.context["cl"].queryset}

    def test_filters_awaiting_answered_and_overdue(self):
        a, b, c = self.make_tickets()
        self.login_as("support")
        self.assertEqual(self.ids("?reply=awaiting"), {a.pk})   # закрытое и отвеченное не ждут
        self.assertEqual(self.ids("?reply=answered"), {b.pk})
        self.assertEqual(self.ids("?deadline=overdue"), {a.pk})  # закрытое не считается просроченным
        self.assertEqual(self.ids(""), {a.pk, b.pk, c.pk})

    def test_customer_follow_up_makes_an_answered_ticket_awaiting_again(self):
        _, b, _ = self.make_tickets()
        add_customer_message(b, FOLLOW_UP)
        self.login_as("support")
        self.assertIn(b.pk, self.ids("?reply=awaiting"))
        self.assertNotIn(b.pk, self.ids("?reply=answered"))

    def test_finance_still_sees_only_refund_tickets(self):
        a, b, c = self.make_tickets()  # a: refund; b, c: не возврат
        self.login_as("finance")
        self.assertEqual(self.ids(""), {a.pk})

    def test_actions_are_written_to_the_audit_log(self):
        user = self.login_as("support")
        url = "/admin/shop/supportticket/"
        self.client.post(url, {"action": "take_in_work", "_selected_action": [self.ticket.pk]})
        self.client.post(url, {"action": "close_selected", "_selected_action": [self.ticket.pk]})
        actions = list(AuditLog.objects.order_by("log_id").values_list("action", "actor", "details"))
        self.assertEqual(actions, [
            ("ticket_taken", user.username, "open -> in_progress"),
            ("ticket_closed", user.username, "in_progress -> closed"),
        ])

    def test_status_change_in_the_form_is_logged(self):
        self.login_as("support")
        self.reply("ok", status="in_progress")
        self.assertTrue(AuditLog.objects.filter(action="ticket_status", details="open -> in_progress").exists())


class AuditLogAccessTests(BaseCase):
    def setUp(self):
        super().setUp()
        self.entry = AuditLog.objects.create(actor="demo_support", action="ticket_reply",
                                             object_type="support_ticket", object_id="1")

    def test_admin_and_manager_can_view(self):
        self.client.force_login(User.objects.create_superuser("boss", password="x"))
        self.assertEqual(self.client.get("/admin/shop/auditlog/").status_code, 200)
        self.login_as("manager")
        self.assertEqual(self.client.get("/admin/shop/auditlog/").status_code, 200)

    def test_other_roles_cannot_view(self):
        for role in ("support", "finance", "warehouse"):
            self.login_as(role)
            self.assertEqual(self.client.get("/admin/shop/auditlog/").status_code, 403, role)

    def test_nobody_can_add_change_or_delete_entries_not_even_admin(self):
        self.client.force_login(User.objects.create_superuser("boss", password="x"))
        self.assertEqual(self.client.get("/admin/shop/auditlog/add/").status_code, 403)
        self.assertEqual(self.client.post(f"/admin/shop/auditlog/{self.entry.pk}/change/",
                                          {"actor": "someone else"}).status_code, 403)
        self.assertEqual(self.client.post(f"/admin/shop/auditlog/{self.entry.pk}/delete/",
                                          {"post": "yes"}).status_code, 403)
        self.entry.refresh_from_db()
        self.assertEqual(self.entry.actor, "demo_support")

    def test_refund_is_written_to_the_audit_log(self):
        user = self.login_as("finance")
        payment = Payment.objects.create(order=self.aidar_order, transaction_id="T-1", amount=100, status="success")
        with mock.patch("shop.admin.refund_payment"):  # сам возврат проверен в своих тестах
            self.client.post("/admin/shop/payment/", {"action": "refund_defective", "_selected_action": [payment.pk]})
        entry = AuditLog.objects.get(action="payment_refund")
        self.assertEqual((entry.actor, entry.object_id), (user.username, str(payment.pk)))
        self.assertIn("defective", entry.details)


# ---------------------------------------------------------------- блокировка входа

@override_settings(PASSWORD_HASHERS=FAST_HASH)
class LoginLockTests(BaseCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user("buyer@example.com", email="buyer@example.com", password="Right-pass-77")
        User.objects.create_user("other@example.com", email="other@example.com", password="Right-pass-77")

    def attempt(self, email="buyer@example.com", password="wrong"):
        return self.client.post("/api/login/", {"email": email, "password": password}, format="json")

    def test_blocked_after_five_wrong_passwords_even_with_the_right_one(self):
        for _ in range(5):
            self.assertEqual(self.attempt().status_code, 401)
        r = self.attempt(password="Right-pass-77")
        self.assertEqual(r.status_code, 429)
        self.assertGreater(r.data["retry_after"], 0)
        self.assertEqual(r["Retry-After"], str(r.data["retry_after"]))

    def test_the_lock_is_per_account(self):
        for _ in range(5):
            self.attempt()
        self.assertEqual(self.attempt("other@example.com", "Right-pass-77").status_code, 200)

    def test_successful_login_resets_the_counter(self):
        for _ in range(3):
            self.attempt()
        self.assertEqual(self.attempt(password="Right-pass-77").status_code, 200)
        for _ in range(3):
            self.assertEqual(self.attempt().status_code, 401)  # снова с нуля, блокировки нет

    def test_four_wrong_passwords_do_not_block(self):
        for _ in range(4):
            self.attempt()
        self.assertEqual(self.attempt(password="Right-pass-77").status_code, 200)

    def test_one_address_trying_many_accounts_is_blocked(self):
        for i in range(30):
            self.attempt(email=f"nobody{i}@example.com")
        self.assertEqual(self.attempt("other@example.com", "Right-pass-77").status_code, 429)

    def test_admin_login_page_is_protected_too(self):
        User.objects.create_superuser("boss", password="Right-pass-77")
        for _ in range(5):
            r = self.client.post("/admin/login/", {"username": "boss", "password": "wrong", "next": "/admin/"})
            self.assertEqual(r.status_code, 200)  # обычная страница с ошибкой
        r = self.client.post("/admin/login/", {"username": "boss", "password": "Right-pass-77", "next": "/admin/"})
        self.assertEqual(r.status_code, 429)
        self.assertIn("Retry-After", r)


# ---------------------------------------------------------------- токены и сброс пароля

@override_settings(PASSWORD_HASHERS=FAST_HASH, FRONTEND_URL="https://shop.example.com")
class PasswordResetAndTokenTests(BaseCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user("buyer@example.com", email="buyer@example.com", password="Old-pass-12345")

    def ask(self, email="buyer@example.com"):
        return self.client.post("/api/password-reset/", {"email": email}, format="json")

    def link_parts(self):
        body = mail.outbox[-1].body
        match = re.search(r"https://shop\.example\.com/reset-password/([^/\s]+)/([^/\s]+)", body)
        self.assertIsNotNone(match, body)
        return match.group(1), match.group(2)

    def confirm(self, uid, token, password="Brand-new-pass-90"):
        return self.client.post("/api/password-reset/confirm/",
                                {"uid": uid, "token": token, "password": password}, format="json")

    def my_tickets(self, token):
        return self.client.get("/api/my-tickets/", HTTP_AUTHORIZATION=f"Bearer {token}")

    # --- сам сброс
    def test_reset_email_contains_a_link_with_uid_and_token(self):
        r = self.ask()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["buyer@example.com"])
        self.link_parts()

    def test_answer_is_the_same_for_unknown_email_and_nothing_is_sent(self):
        known, unknown = self.ask(), self.ask("nobody@example.com")
        self.assertEqual((known.status_code, known.data), (unknown.status_code, unknown.data))
        self.assertEqual(len(mail.outbox), 1)  # только для настоящего адреса

    def test_staff_accounts_cannot_be_reset_this_way(self):
        User.objects.create_user("staff@example.com", email="staff@example.com", password="x", is_staff=True)
        r = self.ask("staff@example.com")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_new_password_works_and_old_one_does_not(self):
        self.ask()
        uid, token = self.link_parts()
        self.assertEqual(self.confirm(uid, token).status_code, 200)
        login = lambda p: self.client.post("/api/login/", {"email": "buyer@example.com", "password": p}, format="json")
        self.assertEqual(login("Brand-new-pass-90").status_code, 200)
        self.assertEqual(login("Old-pass-12345").status_code, 401)

    def test_link_works_only_once(self):
        self.ask()
        uid, token = self.link_parts()
        self.assertEqual(self.confirm(uid, token).status_code, 200)
        self.assertEqual(self.confirm(uid, token, "Another-pass-4567").status_code, 400)

    def test_weak_password_is_rejected_and_nothing_changes(self):
        self.ask()
        uid, token = self.link_parts()
        self.assertEqual(self.confirm(uid, token, "123").status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Old-pass-12345"))
        self.assertEqual(self.confirm(uid, token).status_code, 200)  # ссылка не сгорела от слабого пароля

    def test_expired_link_is_rejected(self):
        self.ask()
        uid, token = self.link_parts()
        with override_settings(PASSWORD_RESET_TIMEOUT=-1):
            self.assertEqual(self.confirm(uid, token).status_code, 400)

    def test_garbage_links_are_rejected(self):
        self.ask()
        uid, token = self.link_parts()
        self.assertEqual(self.confirm("not-a-uid", token).status_code, 400)
        self.assertEqual(self.confirm(uid, "bad-token").status_code, 400)
        self.assertEqual(self.confirm("", "").status_code, 400)

    def test_reset_requests_are_limited(self):
        for _ in range(3):
            self.assertEqual(self.ask().status_code, 200)
        r = self.ask()
        self.assertEqual(r.status_code, 429)
        self.assertEqual(len(mail.outbox), 3)

    def test_an_email_error_does_not_reveal_anything(self):
        with mock.patch("shop.views.send_mail", side_effect=RuntimeError("smtp is down")):
            with self.assertLogs("shop.views", level="ERROR"):  # причина остаётся в журнале сервера
                r = self.ask()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data, self.ask("nobody@example.com").data)

    # --- отзыв старых токенов
    def test_reset_revokes_old_login_tokens(self):
        old = make_token(self.user)
        self.assertEqual(self.my_tickets(old).status_code, 200)
        self.ask()
        self.confirm(*self.link_parts())
        self.assertEqual(self.my_tickets(old).status_code, 401)
        self.user.refresh_from_db()
        self.assertEqual(self.my_tickets(make_token(self.user)).status_code, 200)

    def test_any_password_change_revokes_old_tokens(self):
        old = make_token(self.user)
        self.user.set_password("Changed-by-hand-55")
        self.user.save()
        self.assertEqual(self.my_tickets(old).status_code, 401)

    def test_token_without_password_fingerprint_is_not_accepted(self):
        legacy = signing.dumps({"user_id": self.user.id}, salt=TOKEN_SALT)  # формат до этой недели
        self.assertEqual(self.my_tickets(legacy).status_code, 401)

    def test_fresh_login_token_works(self):
        r = self.client.post("/api/login/", {"email": "buyer@example.com", "password": "Old-pass-12345"}, format="json")
        self.assertEqual(self.my_tickets(r.data["token"]).status_code, 200)


# ---------------------------------------------------------------- миграция: старые обращения -> переписка

class BackfillMigrationTests(TransactionTestCase):
    before = [("shop", "0023_product_available_languages")]
    after = [("shop", "0024_ticket_messages_audit_due")]

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_old_tickets_become_conversations(self):
        executor = MigrationExecutor(connection)
        executor.migrate(self.before)
        old = executor.loader.project_state(self.before).apps
        Customer, Order, Ticket, Employee = (old.get_model("shop", n) for n in ("Customer", "Order", "SupportTicket", "Employee"))
        customer = Customer.objects.create(full_name="Old Buyer", email="old@example.com")
        order = Order.objects.create(customer=customer, status="paid", reserved_until=timezone.now())
        waiting = Ticket.objects.create(order=order, customer=customer, topic="delivery", message="Where is it?")
        answered = Ticket.objects.create(
            order=order, customer=customer, topic="refund", message="Refund me", status="in_progress",
            staff_reply="Refund is on its way", replied_at=timezone.now())
        closed = Ticket.objects.create(order=order, customer=customer, topic="other", message="Old thing", status="closed")

        executor = MigrationExecutor(connection)
        executor.migrate(self.after)
        new = executor.loader.project_state(self.after).apps
        Message, NewTicket = new.get_model("shop", "TicketMessage"), new.get_model("shop", "SupportTicket")

        def thread(ticket):
            return [(m.author, m.text) for m in Message.objects.filter(ticket_id=ticket.pk).order_by("created_at", "message_id")]

        self.assertEqual(thread(waiting), [("customer", "Where is it?")])
        self.assertEqual(thread(answered), [("customer", "Refund me"), ("support", "Refund is on its way")])
        self.assertEqual(thread(closed), [("customer", "Old thing")])
        # срок ответа получают только неотвеченные и незакрытые
        self.assertIsNotNone(NewTicket.objects.get(pk=waiting.pk).due_at)
        self.assertIsNone(NewTicket.objects.get(pk=answered.pk).due_at)
        self.assertIsNone(NewTicket.objects.get(pk=closed.pk).due_at)
