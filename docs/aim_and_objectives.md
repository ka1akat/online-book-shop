# Aim and objectives — Online Book Shop

**Team 3 · Group 3 "Online Shop for books" · Friday 13:00–16:00**
**Author of this document:** 24B032184 (Systems Analysis & Requirements)

## Problem and users
People who buy books online often cannot be sure that a book is really available when they order it. Shop staff (warehouse, finance, support, managers) have the opposite problem: without a reliable system the same last copy can be sold twice, payments can be recorded twice, and the stock numbers stop matching reality.

## Aim
To build an online book shop with a reliable database that reserves books for 15 minutes, handles payment safely, and keeps the stock numbers correct.

## Objectives (each one can be checked)

| # | Objective | How we check it | Status at end-term |
|---|---|---|---|
| 1 | **Correct data.** Store all shop data in PostgreSQL, every table with a primary key that is NOT NULL and UNIQUE; foreign keys protect history (orders, payments, stock log cannot be orphaned). | `shop/test_integrity.py` passes; the database refuses an empty or duplicate key; ERD v3.2 matches `models.py` column by column (`docs/tables_review_week13.md`). | done |
| 2 | **Reservation.** When a customer places an order, hold the books for 15 minutes; every payment ends in exactly one of two results — database updated, or payment rejected and stock unchanged. | reservation tests pass (exact 15 minutes, all-or-nothing payment, no second payment of the same order); acceptance AT-01, AT-03. | done |
| 3 | **No overselling.** Never sell more books than the shop has, even under concurrent buyers. | `shop/test_concurrency.py` on PostgreSQL: 50 simultaneous orders for 10 copies → 10 reservations, 40 refusals, stock never negative; double click on "Pay" → one payment; acceptance AT-13. | done |
| 4 | **Role-based access.** Five staff roles (warehouse, finance, support, manager, admin) each see only the data their job needs; every stock change and every refund is logged with the employee. | roles matrix in `requirements_v3.md` §4; AT-06, AT-11, AT-16b, AT-17; audit log (week 14). | done |
| 5 | **Customer features that depend on correct stock.** Waiting list with back-in-stock notification, wish list, reviews and ratings, support tickets, recommendations — all built on the same product/stock data, never on a copy. | AT-07, AT-20, AT-09, AT-16, AT-27; requirements v5 traceability table. | done (FR-22 manual, FR-23 week 15) |

## Out of scope (agreed)
Pickup orders, real card processing (the payment gateway is simulated), multi-warehouse stock.
