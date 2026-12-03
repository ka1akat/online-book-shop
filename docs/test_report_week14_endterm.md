# Test Report — Week 14 / End-term (04.12.2026)

**Author:** Omerbayeva Aidana (24B032184), Systems Analysis & Requirements
**Tested build:** `main` at `012a44a` (02.12) + my two fixes (DEF-03, DEF-04) — see commits in `backend/shop/`.
**Previous:** `test_report_week13.md` (27.11, 31 / 33).
**How it was run:** `python manage.py test shop` (team suite, SQLite and PostgreSQL) and `docs/acceptance_tests.py` (32 acceptance scenarios against the API on a fresh `seed_books` + `seed_employees` database; race scenario on PostgreSQL).

## 1. Summary

| | Week 13 (27.11) | Week 14 / End-term (04.12) |
|---|---|---|
| Team unit tests | **39 of 101 failed** (DEF-03) | **all pass**: SQLite `OK (skipped=2)` · PostgreSQL `OK` incl. both race tests |
| Acceptance scenarios | 33 (31 pass) | **32 — 32 pass** (criterion FR-18.3 removed by team decision, see §3) |
| DEF-03 red test suite | open 2 weeks | **closed** — commit `fix(tests): DEF-03 …` |
| DEF-04 reports 403 for everyone | open 2 weeks | **closed** — commit `fix(reports): DEF-04 …` + 4 regression tests |
| DEF-05 order readable by number | closed 27.11 | closed |
| Open defects | 2 | **0** |

Status: **On Track.** Every requirement FR-01 – FR-18 that is in scope has a passing acceptance scenario; the four demo components for the end-term (5+ functions, multi-language, search, admin panel) are all exercised by the scenarios below.

## 2. What was fixed this week (by me)

| Defect | Root cause | Fix | Evidence |
|---|---|---|---|
| **DEF-03** — 46 of 108 team tests erroring | (a) `Product.category` became NOT NULL (FR-04, migration 0011) but 16 `Product.objects.create(...)` calls in 8 test files still created books without a category; (b) the production static-files storage (whitenoise manifest, added for the Render deploy) was also active under `manage.py test`, so 12 admin-page tests failed with "Missing staticfiles manifest entry"; (c) two tests were stale after security changes (addresses now need a token; the admin product form needs a category). | New helper `shop/test_helpers.py::make_product()` that fills a default category; all 8 files use it. `config/settings.py`: plain `StaticFilesStorage` when `"test" in sys.argv`. Two stale tests updated to the current rules (and now also assert the 401 for anonymous address listing). | `python manage.py test shop` → `OK (skipped=2)` on SQLite, `OK` on PostgreSQL (race tests included). |
| **DEF-04** — `/api/reports/demand/`, `/api/reports/monthly-sales/` → 403 for everyone | The two `@api_view` functions declared `permission_classes` but no `authentication_classes`; the project default is "no authentication", so `request.user` was always anonymous and the role check failed even for `manager`/`admin`. `LowStockView` had the two lines and worked. | `@authentication_classes([SessionAuthentication, BasicAuthentication])` on both views + `shop/test_reports_access.py` (manager 200/200, warehouse 200/403, finance 403, anonymous 401/403, bad month 400). | AT-18 PASS; 4 new tests pass. |

## 3. Acceptance results — 32 / 32

| ID | Requirement | Scenario | Result |
|---|---|---|---|
| AT-01 | FR-02, BR-01 | Order → pay → stock 25→24, STOCK_LOG `sale`, PAYMENTS `success` | PASS |
| AT-02 | FR-01, FR-03 | Book with stock 0 → 409 | PASS |
| AT-03 | FR-08 | Expired reservation → 409, `cancelled`, stock unchanged | PASS |
| AT-04 / 04b | FR-04 | Book without category → 400; category filter returns exactly that category's books | PASS |
| AT-05 / 05b | FR-05, FR-10 | Delivery order without address → 400; fee +1000 / +1500 | PASS |
| AT-06 / 06b | FR-06 | finance → 403 on stock; warehouse change logged with employee_id | PASS |
| AT-07 | FR-07 | "Notify me": 201, duplicate → 200 (1 row), in-stock book → 400 | PASS |
| AT-08 | FR-09 | Refund: refunded / cancelled / stock +1 / log; 2nd refund rejected | PASS |
| AT-09 / 10 / 12 | FR-11 | One review per customer, rating 1–5, login; price and rating filters | PASS |
| AT-11 | FR-09 crit. 5 | support cannot refund in admin → 403 | PASS |
| AT-13 | BR-03, BR-04 | Race: two buyers for the last copy; double click on Pay (PostgreSQL) | PASS |
| AT-14 | FR-12 | Book page: description, category, rating, year; 404 for unknown id | PASS |
| AT-15 | FR-13 | Shop review: login, one per customer, 1–5, separate from book reviews | PASS |
| AT-16 / 16b | FR-14 | Ticket on own order 201; other's → 404; support sees tickets, not payments | PASS |
| AT-17 | FR-15 | `seed_employees` ×2 → 5 demo employees, one per role; warehouse cannot open Customers | PASS |
| **AT-18** | FR-16 | Manager opens demand and monthly-sales reports; bad month 400; finance/anonymous 403 | **PASS (was FAIL)** |
| AT-19 / 19b | FR-17 | My orders — own only; order by number → 404, by secret code → 200 | PASS |
| AT-20 | FR-18 | Wishlist: login, one row per book, per customer, remove | PASS |
| AT-21 | FR-07+ | Restock → request `notified`, customer gets a notification | PASS |
| AT-22 – 24 | FR-14 | Support reply visible to owner only; message moderation; tickets on order page | PASS |
| AT-25 – 27 | FR-19, FR-20 | Top rated; similar books; favourite categories → "For you" | PASS |

Removed: AT-20b (FR-18 crit. 3 "wishlist → waiting list") — team decision 27.11: the two lists stay separate; criterion deleted from requirements v5.

## 4. End-term demo components — coverage

| Component | Evidence (scenario / place) | Status |
|---|---|---|
| 5 or more functions | AT-01 purchase, AT-08 refund, AT-14 book page, AT-16 support, AT-20 wishlist, AT-27 recommendations | works |
| Multi-language | catalog RU/EN switch (`frontend/src/app/services/language.service.ts`, 40 books translated) — manual check on the site | works |
| Search | `GET /api/products/?search=` + filters (AT-04b, AT-10, AT-12) | works |
| Admin panel | Django admin with 5 roles (AT-06, AT-11, AT-16b, AT-17) + audit log | works |

## 5. Still open for the final (not defects — data-model clean-up from `tables_review_week13.md`)

| # | Item | Owner |
|---|---|---|
| T-1 | drop 7 legacy columns (`genre`, `changed_by`, `street`, `building`, `employee.login/full_name/password_hash`) | Sabina, Moldyr |
| T-2 | `orders.address_id` NOT NULL | Sabina |
| T-6 | `products.available_languages` JSON list → `product_languages` table (1NF) | Sabina |
| NFR-01 | `seed_employees` in `build.sh`, demo logins + URL in README | Karakat |
