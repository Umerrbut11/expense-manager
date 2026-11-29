# Expense Manager

A secure Django web app for tracking personal spending in US dollars and Pakistani rupees.
Each user gets a private dashboard with totals, monthly comparisons, interactive charts, search and filters.

![Dashboard](docs/dashboard.png)

## Features

- **Accounts:** sign up, log in and log out. Every page needs a login, and every user sees only their own expenses.
- **Dashboard:** total spent, this month vs last month for each currency, and your most frequent category.
- **Interactive charts:** switch between PKR and USD and between *By category* (doughnut with a clickable legend) and
  *Last 6 months* (bar chart). Dollars and rupees are never added together.
- **Search and filters:** search titles, filter by month and category, with pages of 10 expenses.
- **Quick entry:** category buttons, a live preview of the amount, *Today / Yesterday* shortcuts, and the currency you
  used last is chosen for you.
- **Dark mode**, toast messages and a phone-friendly layout.

| Add an expense | Dark mode |
|---|---|
| ![Add expense](docs/add_expense.png) | ![Dark mode](docs/dashboard_dark.png) |

## Security

The app was tested against a 20-point security checklist with 49 real attacks (all blocked): login rate limiting
(also on the admin), per-user data access, CSRF protection, input validation, a strict Content-Security-Policy with
no inline code, Subresource Integrity on the Chart.js file, hardened cookies and headers, and debug off by default.
See **[docs/SECURITY_REPORT.md](docs/SECURITY_REPORT.md)** for the full before/after report.

## Tech stack

Python · Django 6 · JavaScript · Chart.js · HTML · CSS · SQLite

## Run it locally

```bash
python -m venv venv
venv\Scripts\activate            # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env           # macOS/Linux: cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/, click **Create an account**, and start adding expenses.

### Settings (environment variables or `.env`)

| Variable | Meaning |
|---|---|
| `DJANGO_DEBUG` | `True` for local development. Off by default. |
| `DJANGO_SECRET_KEY` | Required when debug is off. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names. |
| `DJANGO_ADMIN_URL` | Address of the admin site (default `admin/`). |

## Tests

```bash
pip install -r requirements-dev.txt
python manage.py test             # 33 tests, about 91% coverage
python security/pentest.py        # attack script, see docs/SECURITY_REPORT.md
```

## Project structure

```
expense_manager/     Settings (security headers, CSP, cookies) and URLs
tracker/
  models.py          Expense (amount limits, currency, category)
  forms.py           Expense and sign-up forms with validation
  views.py           Dashboard, add/edit/delete, sign-up, rate-limited login
  security.py        Failed-login lock-out
  admin_guard.py     Same lock-out on the admin login
  static/            CSS and JavaScript (no inline code, so the CSP stays strict)
  tests/             Unit and integration tests
security/            Attack script and its before/after results
```

## License

MIT. See [LICENSE](LICENSE).
