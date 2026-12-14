# Ebai — Inventory & Shopping Cart Web App

A multi-role, real-time inventory management, analytics, and storefront checkout app built with [Python Reflex](https://reflex.dev/docs/) and ready for **Reflex Cloud**.

## Setup (Local)

```bash
python -m venv venv
venv\Scripts\activate          # Windows (Linux/macOS: source venv/bin/activate)
pip install -r requirements.txt
reflex run
```

Then open http://localhost:3000.

## Deploying to Render (Free Single-Port Docker)

This repository includes a multi-stage [`Dockerfile`](Dockerfile), [`serve_prod.py`](serve_prod.py), and [`render.yaml`](render.yaml) Blueprint so Render hosts both the pre-built frontend and Python WebSocket backend on **one single free URL** with real-time `rx.SharedState` sync (`GRANIAN_WORKERS=1`):

1. Push your latest commit to GitHub (`Traumerei-lrv/IT_ELECTIVE4`).
2. Sign in to [dashboard.render.com](https://dashboard.render.com) (free account, no credit card needed).
3. Click **New + → Blueprint** (or **New + → Web Service** → connect your GitHub repo → Runtime: **Docker** → Instance Type: **Free** → Region: **Singapore**).
4. Render automatically detects `render.yaml` + `Dockerfile`, pre-builds the frontend during Docker build, checks `/ping`, and publishes your live HTTPS URL (e.g. `https://ebai-inventory.onrender.com`).

> **Note on Render Free tier & SQLite:** Free Render web services spin down after 15 minutes of inactivity (first load wakes in ~30–50s) and reset ephemeral disk on redeploy/restart; `ebai/data.py` auto-creates and seeds `ebai.db` cleanly on every boot.

## Deploying to Reflex Cloud

This repository includes a validated [`cloud.yml`](cloud.yml) configured for Reflex Cloud (single-region `sin`, `c1m1`, `include_db: true`):

```bash
# 1. Authenticate your Reflex Cloud account (opens browser login)
reflex login

# 2. Optional: check Reflex Cloud readiness & security scan
reflex cloud scan

# 3. Deploy to Reflex Cloud using cloud.yml
reflex deploy
```

Useful post-deploy commands:

```bash
reflex cloud apps status
reflex cloud apps logs
```

> **Note on SQLite persistence in the cloud:** `include_db: true` bundles `ebai.db` on deploy, and `ebai/data.py` runs SQLite in WAL mode and auto-seeds if the DB does not exist. Because container disks on cloud VMs can reset across redeployments or restarts, treat runtime SQLite writes as ephemeral unless backed by an external database or persistent volume.

## Demo accounts

| Role  | Username | Password   |
|-------|----------|------------|
| Admin | `admin`  | `admin123` |
| User  | `user`   | `user123`  |

## Project structure

```text
ebai/
  ebai.py                    app entry point, route registration
  models.py                  Product / CartItem / Order / ProductSales & stock-tag rules
  data.py                    SQLite WAL store, indexes, atomic checkout & snapshot/analytics queries
  state/
    store_sync.py            StoreSyncState (rx.SharedState) - real-time cross-session sync & chart datasets
    auth.py                  AuthState      - login (uncontrolled form), logout, route guards
    inventory.py             InventoryState - admin CRUD modal, search/status filters
    cart.py                  CartState      - storefront filters, immutable cart ops, checkout
  pages/
    landing.py               public landing page     "/"
    login.py                 login screen            "/login"
    admin_inventory.py       admin inventory + live charts "/admin"
    admin_analytics.py       admin analytics suite   "/admin/analytics"
    admin_orders.py          admin order log + trend "/admin/orders"
    store.py                 user storefront         "/store"
    cart.py                  user cart + checkout    "/cart"
  components/
    navbar.py                responsive sticky header (desktop pills + mobile menu)
    charts.py                responsive Recharts visualizations (light/dark aware)
    common.py                status badge, KPI stat card, product image resolver
    logo.py                  auto light/dark brand logo
cloud.yml                    Reflex Cloud deployment config
rxconfig.py                  Reflex configuration
requirements.txt             Python dependencies
```

## Routes and menu

| Route              | Access     | Menu label | Guard                       |
|--------------------|------------|------------|-----------------------------|
| `/`                | public     | —          | shows Get Started / Open Workspace |
| `/login`           | public     | —          | redirects a signed-in account to its dashboard |
| `/admin`           | Admin only | Inventory  | `InventoryState.load_admin` |
| `/admin/analytics` | Admin only | Analytics  | `InventoryState.load_admin` |
| `/admin/orders`    | Admin only | Orders     | `InventoryState.load_admin` |
| `/store`           | User only  | Storefront | `CartState.load_store`      |
| `/cart`            | User only  | Cart       | `CartState.load_store`      |

## Key capabilities

- **Real-time cross-session sync (`rx.SharedState`):** `StoreSyncState` links all connected sessions to `"ebai-store"`. Customer checkouts and Admin inventory edits broadcast over WebSockets automatically—Admin tables, KPI cards, charts, order logs, and User storefront/cart stock update immediately without clicking Refresh.
- **Data visualizations (`rx.recharts`):** Live Stock Health donut, Live Stock Levels bar chart with Low Stock threshold, Inventory Value by Category, Top-Selling Products, and Checkout Revenue Trend area chart.
- **Multi-device responsive UI/UX:** Adaptive navigation (desktop pill bar + mobile hamburger drawer), desktop tables paired with touch-friendly mobile card views across Inventory, Orders, and Cart, responsive modal sizing, and fluid chart containers.
- **Performance & state optimization:** Flat isolated substates, cached `@rx.var(cache=True)` computed properties, uncontrolled forms (zero keystroke round-trips on Login and Add/Edit modals), debounced search (`@rx.event(debounce=220)`), immutable cart updates, and SQLite WAL mode with indexes and single-connection snapshots.
