# AI usage - Online Book Shop (Team 3)

Each team member writes their own section: which AI tool, for what, and what they checked or changed themselves.
The group report (section 7) must match this file.

---

## 24B031781 (ka1akat) - application development

**Tool:** Claude (Anthropic), used as a coding assistant in a chat with access to a copy of the repository.
Every change went through a feature branch and a pull request that I reviewed and merged myself.

| Task | What AI gave me | What I checked or changed |
|---|---|---|
| Book reviews, ratings, catalog filters | Django models, API views, Angular book page and filter panel, tests | Ran `python manage.py test`, checked filters and the one-review-per-customer rule in the browser |
| "Notify me" waiting list, notifications, My orders, Wishlist, My Account | Models and migrations, API endpoints, Angular pages, 16 tests | Tested every page; asked to move My orders, Wishlist and Notifications inside one My Account page |
| Deploy to Render | `render.yaml`, `build.sh`, production settings (WhiteNoise, `dj-database-url`, env variables) | Created the Render Blueprint myself; kept all secrets only in Render environment variables; fixed CORS when Render gave the frontend a different URL |
| Back-in-stock e-mail | First a standard SMTP e-mail backend | SMTP is blocked on Render's free plan, so it was replaced with a small Brevo HTTPS API backend; I created the Brevo account and checked the sent e-mails in the Brevo log |
| Top rated, "For you", similar books | API views, Angular podium and recommendations, 17 tests | Asked to change the big podium cards to compact ones, then to move Top rated to the home page; removed the empty "Uncategorized" category |
| Frontend redesign (dark mode, mobile menu, Stripe Press style, bookshelf catalog, account as a book, welcome book) | CSS and Angular components | Gave the design references and checked every page on the live site in Safari and on the phone; asked for many corrections: shelf as part of the page, slower book animation, same cover for one book everywhere, minus button for the cart, reviews as comment cards |
| Customer photo | Endpoint `/api/account/avatar/`, browser-side resize, 6 tests | Chose to store the photo in the database (Render deletes uploaded files on restart); checked upload, reload, wrong file type and remove |
| Safari bug: pastel background lost after My Account | Found that Safari does not re-check CSS `:has()` | Confirmed the steps in Safari, checked the fix (class `is-account` set from the URL) |

What I did not let AI decide: secrets (Brevo key, admin and demo passwords) were never written in the code or in the chat; I did not change teammates' tests.

---

## 24B032110 (pvpmoldyr) - security and roles

**Tool:** Claude (Anthropic), used as a coding assistant. I decided which features to build and how they should behave, ran the whole project and all tests on my computer, and checked every result before committing.

| Task | What AI gave me | What I checked or changed |
|---|---|---|
| Employee roles and admin permissions (warehouse, finance, support, manager, admin) | Employee model, role check (`permissions.py`), admin permissions, tests | Chose which role sees which table; asked to hide orders from the warehouse and to keep the rules in one place; ran `python manage.py test shop`; logged in to the admin as each role |
| Demo employees | `seed_employees` command: one demo account per role | Chose that passwords are never in the code (random or given on the command line); checked that each role sees only its own tables |
| Refund of a payment; payments cannot be deleted | Refund in one transaction with a row lock, admin actions, tests | Chose the three refund reasons and that only finance and admin can refund; checked refund and stock in the admin |
| Support tickets, replies, My requests page | Models, API, Angular pages, tests | Decided the flow (customer writes, support answers, reply deadlines); tried every page locally |
| Secret order code | `public_code` field and migration, API changes, tests | Chose to use a random code instead of the order number so other customers' orders cannot be guessed |
| Message check for tickets | `moderation.py`: rejects empty, too short, rude, spam and link messages | Chose the rules and the Russian, Kazakh and English word list; tested messages that should pass and fail |
| Audit log, login lock, password reset | `audit.py`, `security.py`, reset pages, tests | Chose the limits (5 failed logins, 10 minutes, also on the admin login page); checked the lock in the browser and in the admin |

What I did not let AI decide: which features to build, who gets which permissions, and what is stored in the database. No real passwords or API keys are stored in the repository: demo passwords and the production secret key come from environment variables.

---

## 24B030290 (ayaulvm) - order process and concurrency tests

**Tool:** Claude (Anthropic), used as a coding assistant in a chat. I decided what to test and checked every result on my computer before committing.

| Task | What AI gave me | What I checked or changed |
|---|---|---|
| Reservation logic (15-minute hold, expiry, all-or-nothing payment) | services.py functions and tests | Ran the tests, checked in the browser that an expired order cannot be paid |
| Concurrency tests (50 parallel orders for 10 copies, double click on Pay) | test_concurrency.py with threads and PostgreSQL row locks | Ran them on PostgreSQL (they are skipped on SQLite), confirmed 10 reservations / 40 refusals / 1 payment |
| Address saving and listing | API and test | Fixed the test after the endpoint started to require a login |

What I did not let AI decide: the reservation time, what counts as a passed test, and what goes into the database.

## 24B032015 (Sabina385) - database

**Tools:** Codex (OpenAI) on November 6-19, Claude (Anthropic) from November 26, both used as coding assistants.

| Task | What AI gave me | What I checked or changed |
|---|---|---|
| Database by ERD v2 | Codex: `Category`, `Address` and `StockRequest` models with primary and foreign keys, migration `0004_erd_v2`, the new tables in the admin panel, `POST /api/products/` so that staff can add a book | Checked in Postman the list of books and adding a book; the new catalog look did not suit us, so I returned the original one |
| Category filters and delivery addresses | Codex: `/api/categories/` and `/api/addresses/`, category buttons in the catalog, address form in the cart, delivery price 1,000 ₸ inside the city and 1,500 ₸ outside, 3 tests | Checked in Postman the category filter, search, saving an address, creating and paying for an order |
| Shop reviews, book details and reports | Codex: `store_reviews` table and Shop reviews page, book description and year, a choice of saved addresses in the cart, two reports for staff (monthly sales, most requested books) | Checked in Postman book details, book and shop reviews; found that the reports did not open for me, and the team fixed it (DEF-04) |
| Catalog of 40 books in 10 categories | Claude: data for 40 books, new fields (pages, edition, languages), migrations `0022` and `0023`, command `seed_books --only-missing` that adds new books on the server without changing stock and prices | Rejected the first redesign and kept the old look: only new books, scrolling down and all categories on the main screen |
| Russian translation and search | Claude: EN/RU switch, translated pages, error messages and all 40 books; search by the beginning of a word, where "е" and "ё" are the same letter | Corrected the Russian stock label to "Остаток 7"; checked every page and every block of the site in both languages (EN and RU) |
| Book covers | Claude: covers for 40 books stored in the project, one component for all pages; if a picture does not load, the title and author are shown | Added the covers of two books myself; noticed that they did not appear on the site, and this was fixed; kept the new site design unchanged |
| Promo codes, delivery status, staff page | Claude: `promo_codes` and `delivery_events` tables, discount in the cart, 4 delivery steps (processing, packed, on the way, delivered), `/staff` page with sales, delivery, stock and support, 13 tests | Chose these features; decided that staff see this page after login and customers do not; chose to have a demo employee for each role |
| Security of customer data | Claude: found that a stranger could add an address to another account, change a customer's name and phone, or cancel a reservation; closed these gaps and added tests | Went through the list of problems in the project and decided to fix security before everything else |

What I did not let AI decide: which features to build, how the catalog should look, and when my work is pushed to GitHub. No real passwords or API keys are stored in the repository.

## 24B032184 (vuvpiv) - systems analysis and testing

**Tool:** Claude (Anthropic), used in a chat as an assistant for analysis documents and acceptance testing. I decided what to require, what to test and what counts as a defect; every number in my reports comes from my own runs.

| Task | What AI gave me | What I checked or changed |
|---|---|---|
| Requirements v2–v5 (FR-01 – FR-23, business rules, roles matrix) | Draft tables of requirements and acceptance criteria from my notes and the team plan | Rewrote every criterion to something checkable; removed FR-18 crit. 3 after the team decision; corrected my own FR-08 after testing showed that stock is not reduced at reservation |
| ERD v2 – v3.2, use-case diagram | An HTML/SVG renderer that draws tables and relations from a column list | Exported the real columns from `models.py` (`apps.get_models()`), checked every FK and cardinality against the code, marked the 7 legacy columns myself (`docs/tables_review_week13.md`) |
| Acceptance test script `docs/acceptance_tests.py` | First version with 13 scenarios | Ran it every week on a fresh `seed_books` + `seed_employees` database (11/13 → 24/27 → 31/33 → 32/32); replaced hard-coded expectations with database checks; added 19 scenarios; checked every FAIL by hand before logging DEF-01 … DEF-05 |
| Fix DEF-03 (red test suite) and DEF-04 (reports 403) | Patch proposals: `test_helpers.py`, replacement script for 8 test files, `authentication_classes` for the report views | Rejected AI's proposal to put a default category into the model (it would hide the FR-04 violation) — the default lives only in the test helper; fixed broken imports in 4 files by hand; wrote the expected codes of `test_reports_access.py` from the roles matrix; ran the suite on SQLite and PostgreSQL before committing |
| Weekly test reports and English wording | Structure and wording | All results, counts and commit links are from my own runs and commits |

What I did not let AI decide: which requirements the team builds, what is accepted or rejected, and which findings become defects with an owner and a deadline.
