# seed/ - demo data

| File / command | What it creates |
|---|---|
| `seed/catalog.json` | 10 categories and 40 books (title, author, description, price, stock, year, pages, language) - the same data as `python manage.py seed_books` |
| `python manage.py seed_books` | the 40-book catalog (code: `backend/shop/catalog_data.py`); `--only-missing` adds only books that are not in the database yet |
| `python manage.py seed_employees --password <your-password>` | 5 demo employees, one per role: `demo_warehouse`, `demo_finance`, `demo_support`, `demo_manager`, `demo_admin` |

Load the catalog from this folder instead of the command (from `backend/`):

```bash
python manage.py migrate
python manage.py loaddata ../seed/catalog.json
```

There is no demo customer with a fixed password: open the site and press **Sign up** in the welcome book.
No passwords are stored in this folder.
