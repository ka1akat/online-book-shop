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

_To be filled in by the team member: tool, tasks, what was checked or changed._

## 24B030290 (ayaulvm) - order process and concurrency tests

_To be filled in by the team member._

## 24B032015 (Sabina385) - database

_To be filled in by the team member._

## 24B032184 (vuvpiv) - systems analysis and testing

_To be filled in by the team member._
