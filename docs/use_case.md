# Use-case model — Online Book Shop

![Use-case diagram](use_case_diagram.png)

File: `docs/use_case_diagram.png` · Author: 24B032184

## Actors

| Actor | Who | Needs |
|---|---|---|
| Customer (guest) | anyone on the site, no login | browse and search the catalog, filter, see a book page, add to cart, place an order with a delivery address, pay |
| Registered customer | customer after login (generalisation of Customer — can do everything a guest can) | "Notify me" waiting list, wish list, reviews of books and of the shop, support tickets, "My orders", favourite categories / recommendations |
| Warehouse | employee role | change stock (every change logged with the employee), see demand and low-stock reports |
| Finance | employee role | refund a payment (one transaction: payment refunded, order cancelled, stock returned), see sales report |
| Support | employee role | reply to and close tickets, ticket conversation, deadlines |
| Manager / Admin | employee role | all reports, audit log, employees and roles |
| Payment gateway | external system (simulated) | confirms or declines the payment |

## Use cases (18)

| # | Use case | Main actor | Requirement | Notes |
|---|---|---|---|---|
| 1 | Browse & search catalog | Customer | FR-12, search | 40 books, RU/EN |
| 2 | Filter by category, price, rating | Customer | FR-04, FR-11 | |
| 3 | View book page & reviews | Customer | FR-12 | «extend»: "Notify me" button appears only when stock = 0 |
| 4 | Add book to cart | Customer | FR-01, FR-03 | blocked when stock = 0 |
| 5 | Place order (delivery address) | Customer | FR-05, FR-10 | «include» Reserve books for 15 min |
| 6 | Reserve books for 15 min | (included) | FR-08, BR-01 | expired reservation is cancelled |
| 7 | Pay for order | Customer + Payment gateway | FR-02 | «include» Reduce stock in one transaction |
| 8 | Reduce stock in one transaction | (included) | BR-02, BR-03, BR-04 | row lock, no overselling |
| 9 | "Notify me" (waiting list) | Registered customer | FR-07, FR-07+, FR-21 | |
| 10 | Manage wish list | Registered customer | FR-18 | «extend» from "Notify me" (separate lists by decision) |
| 11 | Review a book / the shop | Registered customer | FR-11, FR-13 | one per customer |
| 12 | Open support ticket | Registered customer | FR-14, FR-23 | on own order only |
| 13 | My orders / favourite categories | Registered customer | FR-17, FR-20 | |
| 14 | Manage stock (logged) | Warehouse | FR-06 | STOCK_LOG with employee_id |
| 15 | View demand & low-stock reports | Warehouse, Manager | FR-16 | |
| 16 | Refund payment | Finance | FR-09 | returns stock; support cannot |
| 17 | Reply to & close ticket | Support | FR-14, FR-23 | |
| 18 | View sales report, audit log · Manage employees & roles | Manager / Admin | FR-15, FR-16, FR-23 | |

## Main scenario (happy path) — "buy the last copy"
1. Customer searches "1984", opens the book page (stock 1), adds it to the cart.
2. Places the order with a delivery address inside the city → order `reserved`, `reserved_until = now + 15 min`, total = 5000 + 1000.
3. Pays with a valid card → in one transaction: stock 1 → 0, STOCK_LOG `sale −1`, PAYMENTS `success`, order `paid`.
4. A second customer who tries the same book at the same moment gets "out of stock" (AT-13).
5. The second customer presses "Notify me"; when warehouse restocks, the request is marked notified and the customer gets an e-mail (AT-21).
