# ModY Store

A complete professional clothing e-commerce website with admin dashboard, shopping cart, WhatsApp checkout, and review system.

## Run & Operate

- `cd artifacts/mody-store && python3 app.py` — run the Flask server (port 5000)
- Workflow: **ModY Store** — auto-starts the Flask app

## Stack

- Backend: Python 3.12 + Flask 3.0
- Database: SQLite (via Flask-SQLAlchemy ORM — easy to migrate to PostgreSQL)
- Auth: Flask-Login + Werkzeug password hashing
- Frontend: HTML5 + CSS3 + Vanilla JS

## Where things live

- `artifacts/mody-store/app.py` — Flask app, all models + routes
- `artifacts/mody-store/templates/` — Jinja2 HTML templates
- `artifacts/mody-store/templates/admin/` — Admin dashboard templates
- `artifacts/mody-store/static/css/main.css` — All styles (Black/Gold/White theme)
- `artifacts/mody-store/static/js/main.js` — Cart, toasts, sliders, animations
- `artifacts/mody-store/static/uploads/` — Uploaded product images
- `artifacts/mody-store/database/mody_store.db` — SQLite database (auto-created)

## Default Admin Account

- Email: `asdfghjkluhbvgy134@gmail.com`
- Password: `mody_store/admin`
- URL: `/admin`

## Architecture decisions

- SQLAlchemy ORM abstracts all DB queries — swap `SQLALCHEMY_DATABASE_URI` to switch to PostgreSQL with zero code changes
- Session-based cart (no DB) — fast, works for guests browsing
- WhatsApp checkout saves order to DB first, then redirects — orders are always recorded
- Image upload stored in `static/uploads/` with UUID filenames to prevent collisions
- Admin middleware uses `@admin_required` decorator for clean route protection

## Product

- Homepage with horizontal sliders (Featured, New, Best Sellers, per-category)
- Product detail pages with image gallery, color/size selectors, quantity control
- Shopping cart with session persistence
- WhatsApp checkout with automatic order recording
- Customer review system (verified purchase badge for buyers)
- Admin dashboard: products CRUD, orders, users, reviews management
- Analytics: stock alerts, best sellers, order stats

## User preferences

- Theme: Black (#000000), Gold (#D4AF37), White (#FFFFFF)
- WhatsApp number: +201155797789
- All products stored in database, none hardcoded

## Gotchas

- Always run `init_db()` before starting — auto-called via `if __name__ == '__main__'`
- Uploaded images go to `static/uploads/` — back this up when migrating
- To migrate to PostgreSQL: change `SQLALCHEMY_DATABASE_URI` env var, run `db.create_all()`

## Pointers

- See the `pnpm-workspace` skill for Node.js workspace structure
