# Ebai — System Architecture & Implementation Guide

A complete guide explaining how the **Ebai Inventory Management & Storefront Web App** is architected, how each feature works under the hood, and how to present it during a live demo.

---

## 1. System Overview

**Ebai** is a full-stack, multi-role web application built with **Python Reflex (`0.11.0`)**, **Radix Themes**, and **SQLite**. It connects two separate user roles to a single shared inventory database:

- **Admin (`/admin`, `/admin/analytics`, `/admin/orders`)** — Manages the product catalog (Create, Read, Update, Archive, Delete), uploads product photos, tracks stock health via automatic or manual tags (`Low Stock`, `Overstock`, `In Stock`, `Out of Stock`), inspects live `rx.recharts` data visualizations, and monitors incoming checkout order logs in real time without manual refresh.
- **User (`/store`, `/cart`)** — Browses active (non-archived) inventory with product photos, debounced search, category filters, and live stock counts, manages an immutably synced, stock-validated shopping cart, and places orders that immediately deduct stock and broadcast updates to all connected sessions.

---

## 2. Layered Architecture & Project Structure

The codebase strictly separates **UI components** (`rx.Component`), **application state & business logic** (`rx.State`), **data models**, and **SQLite persistence**:

```text
IT_ELECTIVE4/
├── rxconfig.py                     # Reflex config + Radix Blue light/dark theme
├── requirements.txt                # Python dependencies (reflex==0.11.0)
├── ebai.db                         # Local SQLite database (auto-created & seeded)
├── uploaded_files/                 # Runtime directory for Admin-uploaded photos
├── assets/
│   ├── ebai-logo-light.svg         # Brand lockup for light mode
│   ├── ebai-logo-dark.svg          # Brand lockup for dark mode
│   ├── ebai-mark.svg / .png        # Standalone Structured Racking Crest emblem
│   ├── favicon.ico                 # Multi-resolution browser tab icon
│   ├── ebai-hero-illustration.png  # Landing page hero visual
│   ├── ebai-login-illustration.png # Login page visual
│   └── products/                   # Local studio photos for the 5 starter products
└── ebai/
    ├── ebai.py                     # App entry point & route registration
    ├── models.py                   # Dataclasses (Product, CartItem, Order, Account) & stock-tag rules
    ├── data.py                     # SQLite schema, auto-migration, CRUD & atomic checkout
    ├── state/
    │   ├── auth.py                 # AuthState: login, logout, role properties & route guards
    │   ├── inventory.py            # InventoryState: Admin CRUD, photo upload, stock tagging & orders
    │   └── cart.py                 # CartState: Storefront catalogue, cart ops & checkout
    ├── components/
    │   ├── logo.py                 # Auto light/dark brand logo component
    │   ├── navbar.py               # Shared header with role-based dropdown menu & Logout
    │   └── common.py               # Reusable status_badge, stat_card & product_image
    └── pages/
        ├── landing.py              # "/"             Public editorial landing page
        ├── login.py                # "/login"        Dual Admin/User sign-in screen
        ├── admin_inventory.py      # "/admin"        Admin CRUD table, KPI cards & Add/Edit modal
        ├── admin_orders.py         # "/admin/orders" Incoming checkout log
        ├── store.py                # "/store"        User storefront product grid
        └── cart.py                 # "/cart"         User shopping cart & checkout summary
```

### Data & Control Flow

```mermaid
flowchart LR
    UI["Pages & Components\n(rx.Component)"] -->|Triggers @rx.event| STATE["State Layer\n(AuthState / InventoryState / CartState)"]
    STATE -->|Reads & Writes| DATA["Persistence Layer\n(ebai/data.py)"]
    DATA <-->|ACID SQL Transactions| DB[("SQLite\nebai.db")]
    STATE -->|Reactive State Sync| UI
    STATE -->|rx.upload| UPLOADS[("uploaded_files/\nProduct Photos")]
```

---

## 3. How Each Core Module Works

### A. Routing & Role-Based Access Control (`ebai/ebai.py`, `ebai/state/auth.py`)

Every route is registered in `ebai/ebai.py` with an `on_load` guard that executes **on the Python server** before a protected page renders:

| Route | View | Allowed Role | `on_load` Guard | Behavior if Unauthorized |
| :--- | :--- | :--- | :--- | :--- |
| `/` | `landing_page` | Public | None | Shows `GET STARTED` (or `OPEN WORKSPACE` if already signed in) |
| `/login` | `login_page` | Public | `AuthState.redirect_if_logged_in` | Already signed-in users redirect to `/admin` or `/store` |
| `/admin` | `admin_inventory_page` | Admin only | `InventoryState.load_admin` | Anonymous → `/login`; User → error toast + `/store` |
| `/admin/orders` | `admin_orders_page` | Admin only | `InventoryState.load_admin` | Anonymous → `/login`; User → error toast + `/store` |
| `/store` | `store_page` | User only | `CartState.load_store` | Anonymous → `/login`; Admin → `/admin` |
| `/cart` | `cart_page` | User only | `CartState.load_store` | Anonymous → `/login`; Admin → `/admin` |

**How login & logout work:**
1. Submitting the form on `/login` (`submit_login` → `login`) validates credentials against `ACCOUNTS` (`admin`/`admin123` and `user`/`user123`).
2. Valid credentials populate typed session vars (`username: str`, `role: str`), fire a welcome toast, and return `rx.redirect(self.home_route)` (`/admin` for Admin, `/store` for User).
3. Computed `@rx.var` properties (`is_logged_in`, `is_admin`, `is_user`, `current_path`, `home_route`) drive dynamic UI rendering via `rx.cond(...)` (such as switching the navigation dropdown between **ADMIN MENU** and **STORE MENU**).
4. Clicking **Logout** clears `username`, `role`, `error`, and form fields, then redirects to `/login`.

---

### B. Database Layer & Schema (`ebai/data.py`, `ebai/models.py`)

Ebai stores all persistent data in **`ebai.db`** using Python's built-in `sqlite3` module (zero external database server required):

| Table | Purpose | Key Columns |
| :--- | :--- | :--- |
| `products` | Master inventory catalog | `id`, `name`, `category`, `price_cents`, `stock`, `archived`, `image_url`, `manual_status` |
| `orders` | Checkout order headers | `id`, `username`, `placed_at`, `item_count`, `total_cents`, `summary` |
| `order_items` | Line items per checkout | `id`, `order_id` (FK → `orders.id`), `product_id`, `product_name`, `unit_price_cents`, `quantity` |
| `app_meta` | One-time initialization state | `key`, `value` (`seeded = 'yes'`) |

**Key implementation details:**
- **Exact money handling (`_cents`)**: Prices and totals are converted using Python's `Decimal` and stored as integer cents (`price_cents`, `total_cents`) to avoid floating-point rounding bugs (e.g., `PHP 799.00` is stored as `79900`).
- **Automatic schema migration**: On startup (`_initialize()`), Ebai checks `PRAGMA table_info(products)` and safely adds `image_url` if upgrading an older database, then seeds the 5 sample products once without overwriting existing edits or orders.
- **Plain dataclasses for Reflex 0.11**: `Product`, `CartItem`, `Order`, and `Account` are standard Python `@dataclass` models with concrete fields (such as pre-computed `status` and `status_color`), allowing `rx.foreach` to render rows directly on the frontend.

---

### C. Admin Inventory Management & Stock Status Tagging (`ebai/state/inventory.py`, `ebai/pages/admin_inventory.py`)

- **Create & Update (`open_add_form`, `open_edit_form`, `save_item`)**:
  - Opens a single reusable modal (`item_form`) for both creating new items (`editing_id == 0`) and editing existing ones (`editing_id > 0`).
  - `_validate_form()` enforces non-empty Name & Category, non-negative finite Price, and non-negative whole-number Stock before saving to SQLite.
- **Archive vs. Delete (`toggle_archive`, `delete_item`)**:
  - **Archive** flips `archived = 1` so the product disappears from the User storefront while remaining visible (with an `Archived` badge) in Admin for restoration later.
  - **Delete** permanently removes the product row from `products` while preserving historical order records in `orders`/`order_items`.
- **Dynamic + Manual Stock Tagging (`resolve_status` in `ebai/models.py`)**:
  - When a row's tag dropdown is set to **`Auto`**, Ebai computes its status automatically from the stock count:

    | Stock Count | Automatic Status | Badge Color |
    | :--- | :--- | :--- |
    | `0` (or less) | **Out of Stock** | Red |
    | `1` – `10` (`LOW_STOCK_THRESHOLD`) | **Low Stock** | Orange |
    | `11` – `99` | **In Stock** | Green |
    | `100+` (`OVERSTOCK_THRESHOLD`) | **Overstock** | Purple |

  - Selecting **`Low Stock`** or **`Overstock`** in the row dropdown sets `manual_status`, overriding the automatic threshold until switched back to **`Auto`**.

---

### D. Product Photos & File Upload (`ebai/state/inventory.py`, `ebai/components/common.py`)

- **Starter catalog photos** live in `assets/products/` (served at `/products/<file>.jpg`) and work 100% offline.
- **Admin live upload (`handle_photo_upload`)**:
  1. Uses Reflex's `rx.upload` dropzone (`id="product_photo"`) inside the Add/Edit modal with `on_drop` triggering upload immediately upon selecting or dropping an image.
  2. Validates extension (`.png`, `.jpg`, `.jpeg`, `.webp`, `.gif`) and file size (≤ 5 MB).
  3. Saves the file under a unique filename (`prod_<hex><ext>`) inside `rx.get_upload_dir()` (`uploaded_files/`).
- **Unified rendering (`product_image` in `ebai/components/common.py`)**:
  - Static paths starting with `/` render directly from `assets/`; uploaded filenames resolve live via `rx.get_upload_url(image_url)` with no server restart required.
  - Items with no image render a clean dashed `package` icon placeholder so layout heights stay uniform across grids and tables.

---

### E. User Shopping Cart, Validation & Real-Time Admin Sync (`ebai/state/cart.py`, `ebai/data.py`)

```mermaid
sequenceDiagram
    actor User
    participant CartState as CartState (User Session)
    participant DB as SQLite (ebai.db)
    participant Admin as InventoryState (Admin Session)

    User->>CartState: Add / Increment item
    CartState->>DB: Read latest product stock & archived status
    alt Quantity > Available Stock
        CartState-->>User: rx.toast.error("Only X in stock")
    else Within Stock Limit
        CartState-->>User: Update cart & navbar badge count
    end
    User->>CartState: Click Checkout
    CartState->>DB: BEGIN IMMEDIATE transaction + bump revision
    DB->>DB: Re-verify stock, deduct stock, insert order & order_items, COMMIT
    DB-->>CartState: Order confirmation
    CartState->>StoreSync: sync_from_db(force=True) on rx.SharedState ("ebai-store")
    StoreSync-->>Admin: Instant WebSocket delta (stock, KPIs, charts & order log — NO refresh!)
    StoreSync-->>User: Instant WebSocket delta (updated storefront stock)
    CartState-->>User: Clear cart + top-right rx.toast.success
```

### F. Real-Time Sync, Data Visualizations, Performance & Reflex Cloud

- **Real-Time Multi-Session Sync (`ebai/state/store_sync.py`)**: `StoreSyncState(rx.SharedState)` links every connected Admin and User session to the shared `"ebai-store"` token. Whenever any Admin CRUD mutation or User checkout commits to SQLite, `StoreSyncState.sync_from_db(force=True)` reloads via a single-connection `data.snapshot()` and Reflex pushes the minimal delta over WebSocket to every other connected client in real time.
- **Data Visualizations (`ebai/components/charts.py`, `/admin/analytics`)**: Built natively with `rx.recharts` (`ResponsiveContainer`, `PieChart`, `BarChart`, `AreaChart`) backed by `@rx.var(cache=True)` chart series on `StoreSyncState` — updating live in both light and dark modes.
- **Performance & State Optimization**:
  - Flat independent substates (`AuthState`, `InventoryState`, `CartState`) plus shared `StoreSyncState` eliminate duplicated catalogue copies per session.
  - Explicit `cache=True` on computed vars, uncontrolled `rx.form` submissions on Login and Add/Edit modals (zero typing round-trips), debounced search (`@rx.event(debounce=220)`), immutable cart updates (`self.cart = [...]`), and SQLite WAL mode + query indexes.
- **Multi-Device Responsiveness**: Adaptive sticky navbar (inline desktop tabs + mobile hamburger menu), desktop tables paired with touch-friendly mobile card views across `/admin`, `/admin/orders`, and `/cart`, responsive modal sizing, and fluid chart grids.
- **Reflex Cloud Hosting (`cloud.yml`)**: Configured for single-command deployment via `reflex login` and `reflex deploy`.

**Why overselling cannot happen:**
1. **UI guard**: Storefront disables `Add to Cart` when `stock <= 0`; Cart disables `+` when `quantity >= available`.
2. **State guard**: `CartState.add_to_cart()` re-reads live stock from SQLite before incrementing and `_resync_cart()` trims or removes stale lines whenever catalogue stock changes.
3. **Database transaction guard**: `data.checkout()` runs inside `BEGIN IMMEDIATE`, re-checks every item's live `stock` and `archived` flag atomically, deducts `stock = stock - quantity`, writes `orders` + `order_items`, and rolls back completely if any item fails validation.

---

### F. UI/UX & Branding (`rxconfig.py`, `ebai/components/`, `ebai/pages/`)

- **Theme**: Configured in `rxconfig.py` with Radix Themes (`appearance="light"`, `accent_color="blue"`, `radius="medium"`) plus a live light/dark color-mode toggle on every page.
- **Custom Brand Identity**: Vector **Structured Racking Crest** SVG logos (`ebai-logo-light.svg`, `ebai-logo-dark.svg`) switch automatically via `rx.color_mode_cond` in `ebai/components/logo.py`, paired with a multi-size `assets/favicon.ico`.
- **Clean Navigation**: Shared `page_shell` and `navbar` (`ebai/components/navbar.py`) keep all protected views uncluttered by placing role-specific routes inside a single **`☰ Menu`** dropdown alongside one role badge (`ADMIN` or `USER`), the theme toggle, and **Logout**.
- **Immediate Feedback**: All user and admin actions surface non-intrusive `rx.toast` notifications, inline form callouts, and color-coded status badges.

---

## 4. Rubric Alignment Summary

| Graded Area | Weight | Where to Show in Code |
| :--- | :--- | :--- |
| **1. Auth & RBAC** | 20 pts | `ebai/state/auth.py` (`ACCOUNTS`, `login`, `logout`, `require_admin`, `require_user`), `ebai/ebai.py` (`on_load`), `ebai/pages/login.py` |
| **2. Admin CRUD & Stock Tags** | 25 pts | `ebai/pages/admin_inventory.py`, `ebai/state/inventory.py`, `ebai/models.py` (`resolve_status`), `ebai/data.py` |
| **3. User Cart & Checkout** | 20 pts | `ebai/pages/store.py`, `ebai/pages/cart.py`, `ebai/state/cart.py` |
| **4. Real-Time Admin Sync** | 15 pts | `ebai/data.py` (`checkout` atomic transaction), `ebai/pages/admin_orders.py`, `ebai/state/inventory.py` (`refresh`, `load_admin`) |
| **5. Reflex State Architecture** | 10 pts | Strict `pages/` & `components/` vs `state/` split; explicit Python type hints on all 18 state variables across `AuthState`, `InventoryState`, and `CartState` |
| **6. UI/UX & Responsiveness** | 10 pts | `rxconfig.py`, `ebai/pages/landing.py`, `ebai/components/navbar.py`, `ebai/components/common.py`, responsive `rx.grid`, light/dark mode & `rx.toast` |

---

## 5. Step-by-Step Live Demo Script (Side-by-Side Presentation)

1. **Start the app**: Run `reflex run` and open **two browser windows** side by side (one normal window, one incognito/private window so each holds its own session).
2. **Landing & Login (Window 1 — Admin)**:
   - Show the `/` landing page and toggle light/dark mode.
   - Click **Get Started** → `/login`, sign in as **`admin` / `admin123`**.
   - Show the KPI cards, product table with photos, and the **`☰ Menu`** dropdown (`Inventory`, `Orders`).
3. **Admin CRUD, Photo Upload & Stock Tagging**:
   - Click **Add Item**, fill in details + drop a product photo, and save — show the thumbnail appear immediately.
   - Change one item's dropdown from `Auto` to `Low Stock` / `Overstock` to demonstrate manual override, then back to `Auto`.
   - Click the amber **Archive** button on one item to show it hides from the storefront (then restore if desired).
4. **Role Protection Check (Window 2 — User)**:
   - Sign in as **`user` / `user123`** → automatically lands on `/store`.
   - Try typing `/admin` in the address bar → show it blocks access with an `"Admins only."` toast and bounces back to `/store`.
5. **Storefront, Cart Validation & Live Sync**:
   - Browse active items (archived items are hidden; `Out of Stock` items have disabled buttons).
   - Add an item to cart, open **`☰ Menu` → Cart**, test incrementing up to the stock limit (show the `+` button disables / refuses exceeding stock).
   - Click **Checkout** → show the top-right success toast, empty cart, and updated storefront stock count.
   - In **Window 1 (Admin)**, click **Refresh** (or switch **`☰ Menu` → Orders**) → show the exact deducted stock count and the new timestamped order receipt!
6. **Logout**: Click **Logout** in both windows to show session clearing and redirect back to `/login`.

---

## 6. Common Evaluation Q&A Cheat Sheet

- **Q: Why did you separate `ebai/data.py` from `ebai/state/`?**  
  *A: Keeping SQLite queries in `data.py` lets both `InventoryState` (Admin) and `CartState` (User) read and write the exact same single source of truth cleanly, while `state/` focuses purely on reactive Reflex UI state and event handling.*
- **Q: Why are prices stored as `price_cents` integers instead of floats?**  
  *A: Floating-point arithmetic can cause rounding errors in currency totals (like `0.1 + 0.2 != 0.3`). Storing exact integer cents via `Decimal` guarantees accurate checkout totals.*
- **Q: How do you prevent a user from checking out more items than exist in stock?**  
  *A: Three layers: UI button disabling, state-level stock checks in `CartState.add_to_cart`, and a final re-validation inside an atomic `BEGIN IMMEDIATE` SQLite transaction in `data.checkout()`.*
- **Q: How do uploaded product photos appear without restarting Reflex?**  
  *A: Uploaded files are saved to Reflex's `rx.get_upload_dir()` (`uploaded_files/`) and served dynamically by the backend via `rx.get_upload_url()`, while starter photos are served statically from `assets/products/`.*
