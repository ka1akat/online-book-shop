# Competitor analysis and SWOT - Online Book Shop

Team 3 · end-term, 04.12.2026

## Competitors

| Competitor | What they do well | Weak points | How we are different |
|---|---|---|---|
| **Marwin / Meloman** (marwin.kz) | Big book chain with shops in many cities of Kazakhstan; fast delivery through Wolt and Glovo. | Books are mixed with toys, stationery and sweets; online ordering mostly goes through other delivery apps. | We sell only books, show a full book page with reviews and ratings, and tell the customer by e-mail when a sold-out book is back. |
| **Flip.kz** | One of the oldest online shops in Kazakhstan (since 2007): more than 400 000 items, own couriers in 35 cities, pickup points, payment on delivery. | A general marketplace: books are only one category next to cosmetics and electronics, so there are few features made for readers. | Our shop is built for readers: bookshelf catalog, "For you" picks by favourite categories, similar books, wishlist and waiting list. |
| **Kaspi.kz marketplace** | Very popular, many sellers and the convenient Kaspi payment. | Stock, price and description depend on each seller, so the same book can look different or be unavailable after ordering. | One shop with one stock: a book is reserved for 15 minutes at checkout and cannot be sold twice; staff roles keep stock and refunds under control. |

## SWOT

| Strengths | Weaknesses |
|---|---|
| Reliable stock: 15-minute reservation, no overselling (tested with parallel orders on PostgreSQL) | Small catalog (40 books) |
| 5 staff roles; every stock change and refund is logged with the employee | Payment gateway is simulated, no real card payment yet |
| 205 unit tests and 32/32 acceptance scenarios pass | Free hosting: the server sleeps, the free database must be renewed |
| Modern site: dark mode, mobile menu, EN/RU, live on Render | Delivery only, no pickup points |

| Opportunities | Threats |
|---|---|
| Real payment (Kaspi Pay or bank cards) | Big marketplaces (Kaspi, Flip, Wildberries) with lower prices and fast delivery |
| Kazakh language (translations are already prepared) | Customers may not trust a new small shop |
| Partnerships with local publishers and authors | Risks of leaking personal data |
| Mobile app and push notifications | Hosting costs grow with more customers |
