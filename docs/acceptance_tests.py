"""Acceptance tests for Online Book Shop (docs/acceptance_tests.md).
Author: Omerbayeva Aidana (24B032184). Run from backend/ on a fresh seed_books database:
    python manage.py shell < ../docs/acceptance_tests.py
The script writes test rows into the local database, so run it on a copy or re-run seed_books after.
"""
import json
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import Client
from django.test.utils import setup_test_environment
from django.utils import timezone

from shop.models import Category, Customer, Employee, Order, Payment, Product, StockLog, StockRequest, Review
from shop.services import refund_payment, ShopError

setup_test_environment()
c = Client()
results = []

def rec(id_, fr, name, passed, note):
    results.append((id_, fr, name, "PASS" if passed else "FAIL", note))

def post(url, body, **kw):
    return c.post(url, data=json.dumps(body), content_type="application/json", **kw)

ADDR = {"city": "Almaty", "full_address": "Abay 10, apt 25", "within_city": True}
def customer(email="aidana@test.com"):
    return {"full_name": "Aidana O.", "email": email, "phone": "+77010000000"}

# ---------- AT-01 main process: order -> pay -> stock -1, STOCK_LOG sale ----------
p = Product.objects.get(pk="P-1002"); stock0 = p.stock_quantity
r = post("/api/orders/", {"customer": customer(), "items": [{"product_id": "P-1002", "quantity": 1}],
                          "delivery_method": "delivery", "address": ADDR})
order_id = r.json().get("order_id"); order_code = r.json().get("public_code")
r2 = post(f"/api/orders/{order_code}/pay/", {"card_number": "4111111111111111"})
p.refresh_from_db()
log = StockLog.objects.filter(product=p, reason="sale").order_by("-log_id").first()
pay = Payment.objects.filter(order_id=order_id).first()
ok = r.status_code == 201 and r2.status_code == 200 and r2.json()["status"] == "paid" \
     and p.stock_quantity == stock0 - 1 and log and log.change_amount == -1 and pay.status == "success"
rec("AT-01", "FR-02, BR-01", "Order -> pay -> stock -1 -> STOCK_LOG 'sale'", ok,
    f"order {r.status_code}, pay {r2.status_code} status={r2.json().get('status')}, stock {stock0}->{p.stock_quantity}, log={log.change_amount if log else None}, payment={pay.status if pay else None}")

# ---------- AT-02 out of stock ----------
r = post("/api/orders/", {"customer": customer(), "items": [{"product_id": "P-1001", "quantity": 1}],
                          "delivery_method": "delivery", "address": ADDR})
rec("AT-02", "FR-01, FR-03", "Order for a book with stock 0 is rejected", r.status_code == 409,
    f"HTTP {r.status_code}: {r.json().get('detail')}")

# ---------- AT-03 expired reservation ----------
r = post("/api/orders/", {"customer": customer(), "items": [{"product_id": "P-1004", "quantity": 1}],
                          "delivery_method": "delivery", "address": ADDR})
oid = r.json()["order_id"]; ocode = r.json()["public_code"]
Order.objects.filter(pk=oid).update(reserved_until=timezone.now() - timedelta(minutes=1))
stock_before = Product.objects.get(pk="P-1004").stock_quantity
r2 = post(f"/api/orders/{ocode}/pay/", {"card_number": "4111111111111111"})
o = Order.objects.get(pk=oid)
stock_after = Product.objects.get(pk="P-1004").stock_quantity
exp_log = StockLog.objects.filter(product_id="P-1004", reason="reservation_expired").exists()
rec("AT-03", "FR-08", "Expired reservation cannot be paid; order becomes cancelled; stock unchanged",
    r2.status_code == 409 and o.status == "cancelled" and stock_before == stock_after,
    f"pay HTTP {r2.status_code}, order status={o.status}, stock {stock_before}->{stock_after}; "
    f"STOCK_LOG 'reservation_expired' row: {exp_log} (not needed: stock is not reduced at reservation)")

# ---------- AT-04 book without category (warehouse creates product) ----------
u = User.objects.create_user("wh_test", "wh@test.com", "Pass12345!")
Employee.objects.create(user=u, role="warehouse")
c.login(username="wh_test", password="Pass12345!")
r = post("/api/products/", {"product_id": "P-9001", "product_name": "No Category Book", "author": "X",
                            "genre": "Test", "price": "1000.00", "stock_quantity": 3})
created = Product.objects.filter(pk="P-9001").first()
rec("AT-04", "FR-04 (criterion 1)", "Product cannot be saved without category",
    r.status_code == 400 and created is None,
    f"HTTP {r.status_code}; product saved={created is not None}, category={getattr(created,'category_id',None)}")
# FR-04 criterion 3: category filter
fantasy = Category.objects.get(category_name="Fantasy")
r = c.get(f"/api/products/?category_id={fantasy.category_id}")
ids = [x["product_id"] for x in r.json()]
_exp = sorted(Product.objects.filter(category=fantasy).values_list("product_id", flat=True))
rec("AT-04b", "FR-04 (criterion 3)", "Category filter returns exactly the books of that category",
    sorted(ids) == _exp and len(ids) > 0, f"?category_id={fantasy.category_id} -> {len(ids)} books, all Fantasy={sorted(ids)==_exp}")
c.logout()

# ---------- AT-05 order without address ----------
r = post("/api/orders/", {"customer": customer(), "items": [{"product_id": "P-1002", "quantity": 1}],
                          "delivery_method": "delivery"})
rec("AT-05", "FR-05 (criterion 2)", "Delivery order without address is rejected",
    r.status_code == 400, f"HTTP {r.status_code}: {r.json()}")
r_in = post("/api/orders/", {"customer": customer("fee1@test.com"), "items": [{"product_id": "P-1002", "quantity": 1}],
                             "delivery_method": "delivery", "address": {"city": "Almaty", "full_address": "A 1", "within_city": True}})
r_out = post("/api/orders/", {"customer": customer("fee2@test.com"), "items": [{"product_id": "P-1002", "quantity": 1}],
                              "delivery_method": "delivery", "address": {"city": "Almaty", "full_address": "B 2", "within_city": False}})
t_in = float(Order.objects.get(pk=r_in.json()["order_id"]).total); t_out = float(Order.objects.get(pk=r_out.json()["order_id"]).total)
rec("AT-05b", "new FR-10", "Delivery fee: +1000 within city limits, +1500 outside (book 3000)",
    t_in == 4000 and t_out == 4500, f"within_city total={t_in}, outside total={t_out}")

# ---------- AT-06 roles ----------
fu = User.objects.create_user("fin_test", "fin@test.com", "Pass12345!")
Employee.objects.create(user=fu, role="finance")
c.login(username="fin_test", password="Pass12345!")
r = c.get("/api/products/low-stock/")
r2 = post("/api/products/", {"product_id": "P-9002", "product_name": "Fin Book", "author": "X", "genre": "T",
                             "price": "1000.00", "stock_quantity": 1})
c.logout()
rec("AT-06", "FR-06 (criteria 2,3)", "Finance gets 403 on low-stock report and cannot change stock",
    r.status_code == 403 and r2.status_code == 403, f"low-stock HTTP {r.status_code}, POST product HTTP {r2.status_code}")
c.login(username="wh_test", password="Pass12345!")
r = post("/api/products/", {"product_id": "P-9003", "product_name": "Delivery Book", "author": "X", "genre": "T",
                            "category_id": fantasy.category_id, "price": "1000.00", "stock_quantity": 20})
c.logout()
log = StockLog.objects.filter(product_id="P-9003").first()
# T-1: the old text column stock_log.changed_by was dropped; the login now comes from employee -> user.
_login = log.employee.user.username if log is not None and log.employee_id else None
rec("AT-06b", "FR-06 (criterion 5)", "Warehouse stock change is logged with employee_id and login",
    r.status_code == 201 and log is not None and log.employee_id is not None and _login == "wh_test" and log.reason == "delivery",
    f"HTTP {r.status_code}; log: employee_id={getattr(log,'employee_id',None)}, login={_login}, reason={getattr(log,'reason',None)}")

# ---------- AT-07 Notify me ----------
r = post("/api/products/P-1001/notify/", {"email": "aidana@test.com"})
r_dup = post("/api/products/P-1001/notify/", {"email": "aidana@test.com"})
r_instock = post("/api/products/P-1002/notify/", {"email": "aidana@test.com"})
n_req = StockRequest.objects.filter(customer__email="aidana@test.com", product_id="P-1001").count()
rec("AT-07", "FR-07 crit. 1-2", "'Notify me' on an out-of-stock book saves one STOCK_REQUEST; twice -> still one; in-stock book -> 400",
    r.status_code == 201 and r_dup.status_code == 200 and n_req == 1 and r_instock.status_code == 400,
    f"first {r.status_code}, second {r_dup.status_code}, rows={n_req}, in-stock book -> {r_instock.status_code}")

# ---------- AT-08 refund (new FR-09) ----------
pay = Payment.objects.get(order_id=order_id)
stock_before = Product.objects.get(pk="P-1002").stock_quantity
refund_payment(pay.payment_id, reason="customer_request" if "customer_request" in Payment.RefundReason.values else Payment.RefundReason.values[0])
pay.refresh_from_db(); o = Order.objects.get(pk=order_id)
stock_after = Product.objects.get(pk="P-1002").stock_quantity
rl = StockLog.objects.filter(product_id="P-1002", reason="refund").exists()
try:
    refund_payment(pay.payment_id, reason=pay.refund_reason); twice = False
except ShopError:
    twice = True
rec("AT-08", "new FR-09", "Refund: payment refunded, order cancelled, stock +1, STOCK_LOG 'refund', second refund rejected",
    pay.status == "refunded" and o.status == "cancelled" and stock_after == stock_before + 1 and rl and twice,
    f"payment={pay.status}, order={o.status}, stock {stock_before}->{stock_after}, log={rl}, 2nd refund rejected={twice}")

# ---------- AT-09 reviews (new FR-11) ----------
r = post("/api/register/", {"full_name": "Rev User", "email": "rev@test.com", "password": "StrongPass123!"})
token = r.json()["token"]
h = {"HTTP_AUTHORIZATION": f"Bearer {token}"}
r1 = post("/api/products/P-1005/reviews/", {"rating": 5, "comment": "Great"}, **h)
r2 = post("/api/products/P-1005/reviews/", {"rating": 4, "comment": "Changed my mind"}, **h)
r3 = post("/api/products/P-1005/reviews/", {"rating": 6, "comment": "bad rating"}, **h)
r4 = post("/api/products/P-1005/reviews/", {"rating": 5, "comment": "no login"})
n = Review.objects.filter(product_id="P-1005", customer__email="rev@test.com").count()
rec("AT-09", "new FR-11", "One review per customer per book (update, not duplicate); rating 1-5; login required",
    r1.status_code == 201 and r2.status_code == 200 and n == 1 and r3.status_code == 400 and r4.status_code == 401,
    f"first {r1.status_code}, second {r2.status_code}, rows={n}, rating=6 -> {r3.status_code}, anonymous -> {r4.status_code}")

# ---------- AT-10 price filter (new FR-10) ----------
r = c.get("/api/products/?min_price=4000&max_price=6000")
prices = [float(x["price"]) for x in r.json()]
rec("AT-10", "new FR-11", "Price filter 4000-6000 returns only books in range",
    r.status_code == 200 and prices and all(4000 <= x <= 6000 for x in prices), f"prices={prices}")

# ---------- AT-11 refund by non-finance role (admin action) ----------
from django.contrib.auth.models import Permission
_o = post("/api/orders/", {"customer": customer("ref2@test.com"), "items": [{"product_id": "P-1005", "quantity": 1}],
                                   "delivery_method": "delivery", "address": ADDR}).json()
pay2_order = _o["order_id"]
post(f"/api/orders/{_o['public_code']}/pay/", {"card_number": "4111111111111111"})
pay2 = Payment.objects.get(order_id=pay2_order)
su = User.objects.create_user("sup_test", "sup@test.com", "Pass12345!", is_staff=True)
Employee.objects.create(user=su, role="support")
c.login(username="sup_test", password="Pass12345!")
r = c.post("/admin/shop/payment/", {"action": "refund_other", "_selected_action": [pay2.pk]}, follow=True)
c.logout()
pay2.refresh_from_db()
rec("AT-11", "FR-09 (criterion 5)", "Employee with role 'support' cannot refund a payment in admin",
    pay2.status == "success" and r.status_code in (200, 403),
    f"admin refund action by support -> HTTP {r.status_code}, payment status still '{pay2.status}'")

# ---------- AT-12 min_rating filter ----------
r = c.get("/api/products/?min_rating=4")
got = [(x["product_id"], x.get("avg_rating")) for x in r.json()]
rec("AT-12", "FR-11 (criterion 5)", "min_rating=4 returns only books with average rating >= 4; books without reviews excluded",
    r.status_code == 200 and all(x[1] is not None and float(x[1]) >= 4 for x in got) and len(got) >= 1,
    f"result={got}")

# ---------- AT-13 race: two buyers for the last copy (team concurrency test) ----------
import subprocess, sys
rr = subprocess.run([sys.executable, "manage.py", "test", "shop.test_concurrency", "-v", "2"], capture_output=True, text=True)
skipped = "skipped" in rr.stderr and "SQLite" in rr.stderr
rec("AT-13", "BR-03, BR-04", "Two buyers for the last copy / double click on Pay -> only one succeeds (test_concurrency.py)",
    not skipped and "OK" in rr.stderr,
    "requires PostgreSQL row locks — on SQLite the test is SKIPPED; must be run on the team's PostgreSQL" if skipped else rr.stderr.strip().splitlines()[-1])

# ================= Week 12: new functions =================
from shop.models import StoreReview, SupportTicket, WishlistItem
# a logged-in customer for the new functions
r = post("/api/register/", {"full_name": "Week12 User", "email": "w12@test.com", "password": "StrongPass123!"})
H = {"HTTP_AUTHORIZATION": f"Bearer {r.json()['token']}"}
r = post("/api/register/", {"full_name": "Other User", "email": "other@test.com", "password": "StrongPass123!"})
H2 = {"HTTP_AUTHORIZATION": f"Bearer {r.json()['token']}"}

# ---------- AT-14 FR-12 book page ----------
r = c.get("/api/products/P-1004/")
d = r.json()
empty = [p.product_id for p in Product.objects.filter(description="")]
r404 = c.get("/api/products/P-9999/")
rec("AT-14", "FR-12 crit. 1, 4", "Book detail returns description, category name, rating; all seed books have a description; unknown id -> 404",
    r.status_code == 200 and d.get("description") and d.get("category_name") and "avg_rating" in d and not [x for x in empty if x.startswith("P-1")] and r404.status_code == 404,
    f"P-1004: description={bool(d.get('description'))}, category={d.get('category_name')}, year={d.get('publication_year')}; books without description={empty or 'none'}; P-9999 -> {r404.status_code}")

# ---------- AT-15 FR-13 shop review ----------
r1 = post("/api/store-reviews/", {"rating": 5, "comment": "Great shop"}, **H)
r2 = post("/api/store-reviews/", {"rating": 4, "comment": "Changed"}, **H)
r3 = post("/api/store-reviews/", {"rating": 6, "comment": "x"}, **H)
r4 = post("/api/store-reviews/", {"rating": 5, "comment": "anon"})
n = StoreReview.objects.filter(customer__email="w12@test.com").count()
in_book = any(x.get("comment") == "Great shop" for x in c.get("/api/products/P-1005/reviews/").json())
rec("AT-15", "FR-13 crit. 1-3, 5", "Shop review: login required; one per customer (update); rating 1-5; not mixed with book reviews",
    r1.status_code == 201 and r2.status_code == 200 and n == 1 and r3.status_code == 400 and r4.status_code == 401 and not in_book,
    f"first {r1.status_code}, second {r2.status_code}, rows={n}, rating 6 -> {r3.status_code}, anonymous -> {r4.status_code}, appears in book reviews={in_book}")

# ---------- AT-16 FR-14 support ticket ----------
_mo = post("/api/orders/", {"customer": {"full_name": "Week12 User", "email": "w12@test.com", "phone": ""},
                                 "items": [{"product_id": "P-1003", "quantity": 1}], "delivery_method": "delivery", "address": ADDR}).json()
my_order = _mo["order_id"]; my_code = _mo["public_code"]
t1 = post("/api/support/", {"order_id": my_order, "topic": "delivery", "message": "Where is my book?"}, **H)
t2 = post("/api/support/", {"order_id": my_order, "topic": "refund", "message": "This order is not mine but I want a refund."}, **H2)   # other customer
t3 = post("/api/support/", {"order_id": my_order, "topic": "other", "message": "no email, no login"})
tk = SupportTicket.objects.filter(order_id=my_order).first()
rec("AT-16", "FR-14 crit. 1-2, 8", "Ticket on own order -> 201 (status open); on someone else's order -> rejected; no login/email -> 400",
    t1.status_code == 201 and tk and tk.status == "open" and t2.status_code == 404 and t3.status_code == 400,
    f"own order {t1.status_code} status={getattr(tk,'status',None)}, other customer -> {t2.status_code}, anonymous w/o email -> {t3.status_code}")

# AT-16b support role in admin: sees tickets, cannot open payments / refund
su2 = User.objects.create_user("sup2_test", "sup2@test.com", "Pass12345!", is_staff=True)
Employee.objects.create(user=su2, role="support")
from django.contrib.auth.models import Permission
# sync permissions like the real login does
from shop.models import Employee as _E
try:
    from shop.signals import sync_permissions  # noqa
except Exception:
    pass
c.login(username="sup2_test", password="Pass12345!")
rt = c.get("/admin/shop/supportticket/")
rp = c.get("/admin/shop/payment/")
c.logout()
rec("AT-16b", "FR-14 crit. 3, 5", "support sees Support tickets in admin and cannot open Payments",
    rt.status_code == 200 and rp.status_code in (403, 302),
    f"tickets page {rt.status_code}, payments page {rp.status_code}")

# ---------- AT-17 FR-15 seed_employees ----------
from django.core.management import call_command
call_command("seed_employees", password="demo12345", verbosity=0); call_command("seed_employees", password="demo12345", verbosity=0)
demo = Employee.objects.filter(user__username__startswith="demo_")
roles = sorted(demo.values_list("role", flat=True))
c.login(username="demo_warehouse", password="demo12345")
wh_logged = c.get("/admin/").status_code
cust_page = c.get("/admin/shop/customer/").status_code
c.logout()
rec("AT-17", "FR-15 crit. 1, 3, 4", "seed_employees twice -> exactly 5 demo employees, one per role; demo_warehouse can log in and cannot open Customers",
    roles == ["admin", "finance", "manager", "support", "warehouse"] and demo.count() == 5 and wh_logged == 200 and cust_page in (403, 302),
    f"roles={roles}, count={demo.count()}, demo_warehouse /admin/ -> {wh_logged}, Customers -> {cust_page}")

# ---------- AT-18 FR-16 reports ----------
c.login(username="demo_manager", password="demo12345")
rd = c.get("/api/reports/demand/"); rm = c.get("/api/reports/monthly-sales/")
rbad = c.get("/api/reports/monthly-sales/?month=2026-13")
c.logout()
ra = c.get("/api/reports/demand/")
c.login(username="demo_finance", password="demo12345"); rf = c.get("/api/reports/demand/"); c.logout()
demand_ok = rd.status_code == 200 and any(x.get("product_id") == "P-1001" for x in rd.json())
rec("AT-18", "FR-16 crit. 1-4", "Manager opens demand and monthly-sales reports; month=2026-13 -> 400; anonymous/finance -> 403",
    demand_ok and rm.status_code == 200 and rbad.status_code == 400 and ra.status_code in (401, 403) and rf.status_code == 403,
    f"demand {rd.status_code} has P-1001={demand_ok}, monthly {rm.status_code}, bad month -> {rbad.status_code}, anonymous -> {ra.status_code}, finance -> {rf.status_code}")

# ---------- AT-19 FR-17 my orders ----------
mo = c.get("/api/my-orders/", **H); mo_anon = c.get("/api/my-orders/")
mine = [o["order_id"] for o in mo.json()] if mo.status_code == 200 else []
foreign = c.get(f"/api/orders/{my_order}/", **H2)          # old numeric URL
foreign_anon = c.get(f"/api/orders/{my_order}/")
by_code = c.get(f"/api/orders/{my_code}/")
guess = c.get(f"/api/orders/{__import__('uuid').uuid4()}/")
rec("AT-19", "FR-17 crit. 1-2", "My orders: login required; returns only own orders",
    mo.status_code == 200 and mine == [my_order] and mo_anon.status_code == 401,
    f"my-orders {mo.status_code} -> {mine}, anonymous -> {mo_anon.status_code}")
rec("AT-19b", "FR-17 crit. 5 (DEF-05)", "Order cannot be opened by its number; only by its secret code (UUID); a guessed code -> 404",
    foreign.status_code == 404 and foreign_anon.status_code == 404 and by_code.status_code == 200 and guess.status_code == 404,
    f"GET /api/orders/{my_order}/ (number) -> {foreign.status_code}/{foreign_anon.status_code}; by code -> {by_code.status_code}; random code -> {guess.status_code}")

# ---------- AT-20 FR-18 wishlist ----------
w1 = post("/api/wishlist/", {"product_id": "P-1005"}, **H); w2 = post("/api/wishlist/", {"product_id": "P-1005"}, **H)
w3 = post("/api/wishlist/", {"product_id": "P-1001"}, **H)   # out of stock
wl = c.get("/api/wishlist/", **H).json(); wl2 = c.get("/api/wishlist/", **H2).json()
wanon = post("/api/wishlist/", {"product_id": "P-1005"})
auto_req = StockRequest.objects.filter(customer__email="w12@test.com", product_id="P-1001").exists()
dele = c.delete("/api/wishlist/P-1005/", **H)
left = [x["product_id"] for x in c.get("/api/wishlist/", **H).json()]
rec("AT-20", "FR-18 crit. 1, 2, 5", "Wishlist: login required; add twice -> one row; per customer; remove works",
    w1.status_code == 201 and w2.status_code == 200 and wanon.status_code == 401 and len(wl) == 2 and wl2 == [] and dele.status_code == 204 and left == ["P-1001"],
    f"add {w1.status_code}/{w2.status_code}, anonymous {wanon.status_code}, my list={len(wl)} items, other customer's list={len(wl2)}, after delete={left}")
# ---------- AT-21 FR-07+ back in stock notification ----------
post("/api/products/P-1001/notify/", {}, **H)                     # w12 waits for Atomic Habits (stock 0)
# bring it back via refund of a paid order of P-1001? none; use admin stock edit as warehouse
c.login(username="demo_warehouse", password="demo12345")
pa = Product.objects.get(pk="P-1001")
rr = c.post(f"/admin/shop/product/P-1001/change/", {"product_id": "P-1001", "product_name": pa.product_name, "author": pa.author,
            "description": pa.description, "publication_year": pa.publication_year or "",
            "category": pa.category_id, "price": str(pa.price), "stock_quantity": "5",
            # T-6: the product page has an inline table of languages; the admin form expects its management fields
            "languages-TOTAL_FORMS": "0", "languages-INITIAL_FORMS": "0",
            "languages-MIN_NUM_FORMS": "0", "languages-MAX_NUM_FORMS": "1000"})
c.logout()
pa.refresh_from_db()
sr = StockRequest.objects.filter(customer__email="w12@test.com", product_id="P-1001").first()
notes = c.get("/api/notifications/", **H).json() if sr else []
rec("AT-21", "FR-07+ crit. 2-3", "Warehouse adds stock to a waited book -> request notified=true, customer sees a notification",
    pa.stock_quantity == 5 and sr and sr.notified and isinstance(notes, list) and len(notes) >= 1,
    f"stock after admin save={pa.stock_quantity}, notified={getattr(sr,'notified',None)}, notifications={len(notes) if isinstance(notes, list) else notes}")
Product.objects.filter(pk="P-1001").update(stock_quantity=0)

# ================= Week 13: support replies, moderation, deploy =================
# ---------- AT-22 FR-14 support reply visible only to the owner ----------
tk = SupportTicket.objects.filter(order_id=my_order).first()
SupportTicket.objects.filter(pk=tk.pk).update(staff_reply="We shipped it today", replied_at=timezone.now(), status="closed")
mine_t = c.get("/api/my-tickets/", **H); other_t = c.get("/api/my-tickets/", **H2); anon_t = c.get("/api/my-tickets/")
mt = mine_t.json() if mine_t.status_code == 200 else []
rec("AT-22", "FR-14 crit. 3-4", "Support reply: owner sees it in My requests; other customer sees nothing; anonymous -> 401",
    mine_t.status_code == 200 and any(t.get("staff_reply") == "We shipped it today" for t in mt) and other_t.status_code == 200 and other_t.json() == [] and anon_t.status_code == 401,
    f"owner: {mine_t.status_code}, reply present={any(t.get('staff_reply') for t in mt)}; other customer: {len(other_t.json()) if other_t.status_code==200 else other_t.status_code} tickets; anonymous {anon_t.status_code}")

# ---------- AT-23 support message moderation ----------
m_link = post("/api/support/", {"order_id": my_order, "topic": "other", "message": "see http://spam.example.com now"}, **H)
m_short = post("/api/support/", {"order_id": my_order, "topic": "other", "message": "hi"}, **H)
m_junk = post("/api/support/", {"order_id": my_order, "topic": "other", "message": "1234567890 !!!"}, **H)
m_ok = post("/api/support/", {"order_id": my_order, "topic": "delivery", "message": "The courier did not call me before delivery."}, **H)
rec("AT-23", "FR-14 (new rule) message check", "Support message: link -> 400, too short -> 400, no words -> 400, normal text -> 201",
    m_link.status_code == 400 and m_short.status_code == 400 and m_junk.status_code == 400 and m_ok.status_code == 201,
    f"link {m_link.status_code}, short {m_short.status_code}, junk {m_junk.status_code}, normal {m_ok.status_code}")

# ---------- AT-24 order tickets by code ----------
ot = c.get(f"/api/orders/{my_code}/tickets/", **H); ot_anon = c.get(f"/api/orders/{my_code}/tickets/")
rec("AT-24", "FR-14 / FR-17", "Tickets of an order are listed on the order page for its owner",
    ot.status_code == 200 and len(ot.json()) >= 2 and ot_anon.status_code in (401, 403, 404, 200),
    f"owner {ot.status_code} -> {len(ot.json()) if ot.status_code==200 else '-'} tickets; anonymous {ot_anon.status_code}")

# ================= Week 13b: recommendations, top rated =================
# ---------- AT-25 top rated ----------
tr = c.get("/api/products/top-rated/?limit=3")
trj = tr.json() if tr.status_code == 200 else []
ratings = [x.get("avg_rating") for x in trj]
rec("AT-25", "FR-11 / new: top rating", "Top-rated returns at most `limit` books sorted by rating desc; all have a rating",
    tr.status_code == 200 and len(trj) <= 3 and all(r is not None for r in ratings) and ratings == sorted(ratings, reverse=True),
    f"HTTP {tr.status_code}, {len(trj)} books, ratings={ratings}")
# ---------- AT-26 similar books ----------
sm = c.get("/api/products/P-1005/similar/?limit=4")
smj = sm.json() if sm.status_code == 200 else []
rec("AT-26", "new: similar books", "Similar books: same category first, never the book itself, at most limit",
    sm.status_code == 200 and len(smj) <= 4 and all(x["product_id"] != "P-1005" for x in smj) and smj and smj[0].get("category_name") == "Fantasy",
    f"HTTP {sm.status_code}, {[x['product_id'] for x in smj]}, first category={smj[0].get('category_name') if smj else None}")
# ---------- AT-27 favorite categories + recommendations ----------
pr0 = c.get("/api/preferences/")
pr1 = c.put("/api/preferences/", data=json.dumps({"category_ids": [fantasy.category_id]}), content_type="application/json", **H)
pr_bad = c.put("/api/preferences/", data=json.dumps({"category_ids": [9999]}), content_type="application/json", **H)
rc = c.get("/api/recommendations/?limit=5", **H)
rcj = rc.json() if rc.status_code == 200 else {}
books = rcj.get("books", rcj) if isinstance(rcj, dict) else rcj
cats = {b.get("category_name") for b in books} if isinstance(books, list) else set()
rec("AT-27", "new: For you", "Preferences need login; unknown category -> 400; recommendations follow favourite categories and exclude wished books",
    pr0.status_code == 401 and pr1.status_code == 200 and pr_bad.status_code == 400 and rc.status_code == 200 and cats == {"Fantasy"} and all(b["product_id"] != "P-1001" for b in books),
    f"anonymous {pr0.status_code}, save {pr1.status_code}, unknown {pr_bad.status_code}, recommendations {rc.status_code}: {len(books) if isinstance(books, list) else books} books, categories={cats}")

print("\n| ID | Requirement | Scenario | Result | Evidence |")
print("|---|---|---|---|---|")
for row in results:
    print("| " + " | ".join(str(x) for x in row) + " |")
print(f"\nPASS: {sum(1 for r in results if r[3]=='PASS')} / {len(results)}")
