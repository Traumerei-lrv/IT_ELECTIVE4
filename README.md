# Ebai — Inventory & Shopping Cart Web App

A multi-role inventory management and storefront checkout app built with
[Python Reflex](https://reflex.dev/docs/).

## Setup

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
reflex run
```

Then open http://localhost:3000.

## Demo accounts

| Role  | Username | Password |
|-------|----------|----------|
| Admin | `admin`  | `admin123` |
| User  | `user`   | `user123`  |

## Project structure

```
ebai/
  ebai.py                    app entry point, route registration
  models.py                  Product / CartItem / Order / stock-tag rules
  data.py                    SQLite-backed inventory + order log
  state/
    auth.py                  AuthState    - login, logout, route guards
    inventory.py             InventoryState - admin CRUD, tagging, orders
    cart.py                  CartState    - browsing, cart, checkout
  pages/
    login.py                 login screen            "/"
    admin_inventory.py       admin inventory         "/admin"
    admin_orders.py          admin order log         "/admin/orders"
    store.py                 user storefront         "/store"
    cart.py                  user cart + checkout    "/cart"
  components/
    navbar.py                header, role-based menu, page shell
    common.py                status badge, stat card
rxconfig.py                  Reflex configuration
requirements.txt             Python dependencies
```

UI components live under `pages/` and `components/`; all business logic lives in
`rx.State` subclasses under `state/`.

## Routes and menu

| Route           | Access     | Menu label  | Guard |
|-----------------|------------|-------------|-------|
| `/`             | public     | -           | redirects a signed-in account to its dashboard |
| `/admin`        | Admin only | Inventory   | `InventoryState.load_admin` |
| `/admin/orders` | Admin only | Orders      | `InventoryState.load_admin` |
| `/store`        | User only  | Storefront  | `CartState.load_store` |
| `/cart`         | User only  | Cart        | `CartState.load_store` |

## Stock tags

Each item carries a badge. Left on **Auto**, the tag follows the stock count:

| Stock         | Tag           |
|---------------|---------------|
| 0             | Out of Stock  |
| 1 - 10        | Low Stock     |
| 11 - 99       | In Stock      |
| 100 and above | Overstock     |

An Admin can override this per row with the dropdown (**Low Stock** / **Overstock**),
or set it back to **Auto**.

## Database and Admin / User sync

`ebai/data.py` stores products, orders, and order items in `ebai.db` at the
project root. The database file and tables are created automatically on first run.
The sample catalogue is added only once; edits, stock changes, and orders survive
app restarts. The file is ignored by Git, so back it up separately if you need to
keep its data when moving the project.

To use another SQLite file, set `EBAI_DB_PATH` to its path before starting Reflex.
The Admin dashboard reloads the database on page load, menu navigation, and with
the **Refresh** button. Checkout checks stock, deducts it, and records the order
in one transaction. Login still uses the two demo accounts in `state/auth.py`.
