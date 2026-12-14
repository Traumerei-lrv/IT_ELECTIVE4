<!-- reflex managed begin (do not edit inside this block; add custom content outside the markers) -->
# Agents

This project uses the **Reflex agent skills** — up-to-date knowledge for building full-stack Python web apps with [Reflex](https://reflex.dev). Install them first, then use them as described below.

## Installing the Skills

Before working on this project, make sure the Reflex skills are available to you.

### Claude Code

If the skills are not already available, install them yourself by running these shell commands:

```bash
claude plugin marketplace add reflex-dev/agent-skills
claude plugin install reflex@reflex-agent-skills
```

Newly installed plugins load on the next session. After installing, tell the user to restart the session so the skills auto-load; until then, read the skill files directly from `~/.claude/plugins/` when you need them.

### Other agents (Cursor, OpenCode, Codex, Pi)

```
npx skills add reflex-dev/agent-skills
```

Or clone https://github.com/reflex-dev/agent-skills and copy the `skills/` folders into your agent's skill directory (see the repo README for paths).

### Verifying

Before writing or editing any Reflex code, confirm these three skills are available: `reflex-docs`, `setup-python-env`, and `reflex-process-management`. If they are not, STOP and run the install step above — do not proceed without them.

## Using the Skills

### Reflex documentation

For anything about Reflex APIs — components, state management, events, styling, database, routing, authentication — use the **reflex-docs** skill rather than relying on memory. It carries current, version-accurate docs.

### Initializing a new Reflex project

When starting a new Reflex project or setting up a development environment, you **must** follow the **setup-python-env** skill before doing anything else.

Do not skip any steps. Do not assume a virtual environment or Reflex is already available — always verify first by following the skill's instructions in order.

After the environment is ready and Reflex is installed, run:

```bash
reflex init
```

Then proceed with the user's request.

### Managing a Reflex process

When you need to compile, run, reload, or debug a Reflex application, follow the **reflex-process-management** skill for the correct sequence and error investigation steps.
<!-- reflex managed end -->

# Ebai â€” Inventory & Shopping Cart Web App

Course project (IT_ELECTIVE4). Source of truth for requirements:
`Python Reflex Project Instructions.pdf` in this folder.

## Objective
Full-stack, multi-role web app in **Python Reflex** simulating inventory management
plus a storefront checkout. Two distinct workflows â€” **Admin** and **User** â€” with
real-time reactive sync between customer checkouts and admin inventory views.

## Graded requirements (100 pts)

### 1. Authentication & Role-Based Access Control â€” 20 pts
- Dual login: Admin and User accounts (session state, local storage, or DB auth).
- Route/view protection: Users cannot reach or act on Admin panels; Admins land on
  the management dashboard.
- Logout button that clears session state and returns to the login screen.

### 2. Admin Inventory Management (CRUD & Stock Tags) â€” 25 pts
- **Create:** form/modal to add products. Minimum fields: Item Name,
  Category/Description, Price, Stock Quantity.
- **Read:** all inventory items in a structured table or grid.
- **Update:** edit item details, adjust prices, update stock counts.
- **Delete / Archive:** remove or archive an item so it leaves the User storefront.
- **Stock status tagging:** flag items **Low Stock** / **Overstock** â€” manual
  toggle/dropdown or dynamic thresholds â€” with clear visual badges.

### 3. User Shopping Cart & Checkout â€” 20 pts
- Storefront lists only active (non-archived) items with price, available stock,
  and stock status indicator.
- Cart: add item, increment/decrement quantity, remove item.
- Validation: cannot add more than currently available stock.
- Checkout: compute total, finalize order, clear the active cart, show confirmation.

### 4. Real-Time Admin Sync & Stock Updates â€” 15 pts
- Checkout immediately deducts purchased quantities from main inventory.
- Admin dashboard reflects updated stock counts and shows incoming order/checkout
  logs â€” without breaking state or needing a manual DB reset.

### 5. Reflex State Architecture â€” 10 pts
- Separate UI components (`rx.Component`) from business logic (`rx.State`).
- Python type hints on **all** state vars; modular, readable event handlers.

### 6. UI/UX & Responsiveness — 10 pts
- Clean, intuitive layout using `rx.vstack`, `rx.hstack`, `rx.grid`, `rx.table`, etc.
- Immediate visual feedback: badges, alerts, `rx.toast`.
- Full multi-device responsiveness across mobile, tablet, and desktop (adaptive
  navbar, desktop tables paired with touch-friendly mobile card views, responsive
  grids, modals, and charts).

## Additional Project Requirements
- **Reflex Cloud Hosting:** Ready to deploy via `cloud.yml` (`reflex login` +
  `reflex deploy`), keeping `requirements.txt` and `rxconfig.py` cloud-safe.
- **Data Visualizations:** Interactive, responsive `rx.recharts` charts backed
  by live shared state (Stock Health donut, Live Stock Levels bar chart,
  Category Inventory Value bar chart, Checkout Revenue Trend area chart, and
  Top-Selling Products bar chart across `/admin`, `/admin/orders`, and
  `/admin/analytics`).
- **Performance & State Optimization:**
  - Flat, isolated `rx.State` substates (`AuthState`, `InventoryState`,
    `CartState`) plus a single shared `StoreSyncState(rx.SharedState)` so
    inventory data is not duplicated across sessions.
  - Explicit `cache=True` on computed `@rx.var` properties.
  - Uncontrolled `rx.form` submissions on Login and Add/Edit modals (zero
    per-keystroke WebSocket round-trips) and client-side debounced search
    (`@rx.event(debounce=220)` with uncontrolled inputs).
  - SQLite WAL mode, query indexes, revision tracking, and single-connection
    `data.snapshot()` reads.
- **Real-Time State Synchronization (No Manual Refresh):**
  - `StoreSyncState(rx.SharedState)` linked to `"ebai-store"` automatically
    pushes WebSocket deltas to all connected Admin and User tabs whenever
    inventory is modified or a checkout completes.
  - Immutable `CartState.cart` updates so every `+`/`-`/add/remove action
    re-renders immediately without refreshing.

## Deliverables
1. Complete runnable Reflex project folder: `rxconfig.py`, `requirements.txt`,
   `cloud.yml`, all app modules. **Exclude `.web/` and `venv/`.**
2. Hosted deployment on **Reflex Cloud** (`reflex deploy`).
3. Live demo showing Admin and User workflows side by side with real-time sync.

## Working notes
- App name: **Ebai**.
- Keep `.web/` and `venv/` out of the submission (and out of version control).
- Every state var needs an explicit type hint â€” it is directly graded.
- Prefer a single shared inventory source so Admin and User views stay in sync.
