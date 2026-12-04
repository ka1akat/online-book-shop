# Online Book Shop — Requirements v5 (Week 14 / End-term)

**Author:** Omerbayeva Aidana (24B032184), Systems Analysis & Requirements
**Date:** 04.12.2026 · **Extends:** requirements_v4.md (FR-01 – FR-18, BR-01 – BR-10, roles matrix stay valid)
**Purpose:** (1) write down the four functions built in weeks 13–14 without a requirement — top rating, "For you", back-in-stock e-mail, language switch — with acceptance criteria taken from the scenarios that already pass; (2) the security functions added by Moldyr in week 14; (3) record decisions taken since v4.

## 1. Decisions since v4

| Topic | Decision | Effect |
|---|---|---|
| FR-18 crit. 3 (wishlist → waiting list) | Keep the two lists separate (team, 27.11) | criterion removed; AT-20b deleted |
| FR-17 crit. 5 (order of another customer) | Implemented as a secret UUID link (`public_code`) instead of an owner check | criterion rewritten: order opens only by code; number → 404 |
| FR-14 statuses | `open / in_progress / closed` + `topic = refund` instead of a `refund_requested` status | FR-14 text as built |
| DEF-03 / DEF-04 | fixed 03.12 (test suite green on SQLite and PostgreSQL; reports open for manager) | FR-16 accepted |

## 2. New functional requirements

### FR-19 — Top rating and similar books
**Requirement.** The home page shows the 3 top rated books as a showcase (#1–#3, switch with arrows or by title) built from the average review rating; a book page shows up to 4 similar books from the same category.
**Owner.** Karakat. **Data.** none new; `AVG(rating)` computed by the DB.
**Acceptance criteria.** 1) `GET /api/products/top-rated/?limit=N` returns at most N books, sorted by average rating descending, only books that have at least one review. 2) `?category_id=` narrows the top to one category. 3) `GET /api/products/<id>/similar/?limit=4` returns up to 4 books of the same category, never the book itself; if the category has fewer, other books fill the list. 4) The podium on the main page shows rank, title, stars, rating value, number of reviews and price. — **Accepted:** AT-25, AT-26.

### FR-20 — Favourite categories and recommendations ("For you")
**Requirement.** A logged-in customer chooses favourite categories in the account page; the "For you" page recommends books from those categories, excluding books already bought, wished or reviewed. Without chosen favourites, the system infers categories from the wishlist, paid orders and 4–5-star reviews.
**Owner.** Karakat (page), Sabina (table `customer_favorite_categories`, M:N).
**Acceptance criteria.** 1) `GET/PUT /api/preferences/` require login (401 otherwise). 2) `PUT {category_ids:[…]}` replaces the old choice; unknown id → 400. 3) `GET /api/recommendations/?limit=N` → only books from favourite categories, never a book in the wishlist / bought / reviewed by this customer; response says `based_on: favorites | history`. 4) Two customers never see each other's preferences. — **Accepted:** AT-27.

### FR-21 — Back-in-stock e-mail
**Requirement.** When a waited book gets stock > 0 (delivery or refund), every open waiting-list request is marked `notified` and the customer receives an e-mail and an in-site notification.
**Owner.** Karakat (e-mail), Sabina (trigger in `notify_waiting_customers`).
**Acceptance criteria.** 1) Restock from 0 → `notified = true`, `notified_at` set, one e-mail per request, in the same transaction as the stock change. 2) A request already notified is not e-mailed again. 3) If the mail server is down, the stock change still succeeds and the request stays `notified = false` for a retry (BR-11). 4) `GET /api/notifications/` lists unread notifications; reading marks `is_read`. — **Accepted:** AT-21 (API part); e-mail checked by the team test `test_top_rated_email_preferences`.

### FR-22 — Language switch (multi-language)
**Requirement.** The site can be shown in Russian or English; the choice is kept per browser; catalog texts (titles, categories, descriptions) exist in both languages for all 40 seed books; UI labels are translated.
**Owner.** Sabina (catalog texts), Karakat (UI).
**Acceptance criteria.** 1) Switching language changes all visible UI labels without a page reload. 2) Every seed book has a non-empty title, category name and description in both languages. 3) The choice survives a page refresh (kept in the browser). 4) The API is language-neutral: ids, prices and stock are the same in both languages. — **To accept at the demo** (manual).

### FR-23 — Ticket conversation, deadlines and audit (security, week 14)
**Requirement.** A support ticket is a conversation: customer and support exchange messages (`TICKET_MESSAGES`); each ticket has a reply deadline (`due_at`); every admin action on tickets and payments is written to `AUDIT_LOG`; employee login is locked after repeated failures and a password reset flow exists.
**Owner.** Moldyr.
**Acceptance criteria.** 1) Customer and support messages are stored with `author` and time; the customer sees only own tickets' messages; another customer → 404. 2) `due_at` is set on creation; overdue open tickets are highlighted for support. 3) Every refund and ticket status change creates an `AUDIT_LOG` row with `actor`, `action`, `object_type`, `object_id`. 4) After N failed logins the employee account is locked for a period; a reset link lets the user set a new password; the old one stops working. — **To accept:** scenarios AT-28 – AT-31 in week 15.

## 3. Business rules added
| ID | Rule |
|---|---|
| BR-11 | A failed e-mail never rolls back a stock change; notification is retried, the sale is not. |
| BR-12 | Recommendations never include a book the customer already has (bought, wished, reviewed). |
| BR-13 | Every state change made by an employee on tickets or payments is audited (who, what, when). |

## 4. Data model (ERD v3.2)
17 tables = 15 (v3.1) + `TICKET_MESSAGES` + `AUDIT_LOG`; `SUPPORT_TICKETS.due_at` added. Open clean-up items T-1, T-2, T-6 from `tables_review_week13.md` remain for the final. See `docs/ERD_v3.2_OnlineBookShop.png`.

## 5. Requirement → test traceability (end-term)
| Requirement | Scenarios | Status |
|---|---|---|
| FR-01 – FR-03 | AT-01, AT-02 | accepted |
| FR-04 | AT-04, AT-04b | accepted |
| FR-05, FR-10 | AT-05, AT-05b | accepted |
| FR-06 | AT-06, AT-06b | accepted |
| FR-07 / FR-07+ | AT-07, AT-21 | accepted |
| FR-08 | AT-03 | accepted |
| FR-09 | AT-08, AT-11 | accepted |
| FR-11 | AT-09, AT-10, AT-12 | accepted |
| FR-12 – FR-15 | AT-14 – AT-17 | accepted |
| FR-16 | AT-18 | accepted (after DEF-04) |
| FR-17, FR-18 | AT-19, AT-19b, AT-20 | accepted |
| FR-19, FR-20 | AT-25 – AT-27 | accepted |
| FR-21 | AT-21 + team e-mail test | accepted |
| FR-22 | manual at demo | pending |
| FR-23 | AT-28 – AT-31 | planned (week 15) |
| BR-03, BR-04 | AT-13 (PostgreSQL) | accepted |

## 6. Next step (Aidana, final)
1. Scenarios AT-28 – AT-31 for FR-23 and the manual check of FR-22; target 36 / 36.
2. Re-run `docs/acceptance_tests.py` on the Render deployment.
3. ERD v3.3 after the clean-up migration (T-1, T-2, T-6).
