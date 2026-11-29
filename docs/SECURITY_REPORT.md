# Security and Testing Report: Expense Manager

**Date:** 30 November 2026
**Scope:** the Django web app in this repository.
**Method:** code review against a 20-point security checklist, then real attacks against a locally running copy
(before and after the fixes), unit and integration tests, and automated scanners.

## Summary

| | Before | After |
|---|---|---|
| Attack script (`security/pentest.py`) | 38 of 49 blocked | **49 of 49 blocked** |
| Automated tests | 6 | **33** (all pass) |
| Test coverage | not measured | **91%** |
| `bandit` security scan | not run | **0 issues** |
| `pip-audit` (known vulnerable packages) | not run | **0 found** |
| `manage.py check --deploy` (debug off) | 5 warnings | **1 warning** (HSTS preload, a deliberate choice) |

The original app already did several important things right: every view needed a login, every query was filtered by
the logged-in user (so one user could not open, edit or delete another user's expense), logout was POST only, and
Django escaped all output. The "before" run was made with the app's default settings, exactly as a new user would run it.
Results are in `security/pentest_results_before.json` and `security/pentest_results.json`.

## The 20-point checklist

| # | Check | What was wrong before | What was done | How it was verified |
|---|---|---|---|---|
| 1 | Hide API keys | No API keys are used. | Nothing needed. | Code search. |
| 2 | Check env variables | `SECRET_KEY` had a hard-coded fallback that would also be used in production. | The secret key must come from the environment when debug is off, or the app refuses to start. Added `.env` support and `.env.example`. | Test `test_debug_is_off_by_default_and_needs_a_secret_key`; `check --deploy`. |
| 3 | Protect admin routes | Admin at the well-known `/admin/` with unlimited password guesses. | Admin address is configurable (`DJANGO_ADMIN_URL`); the admin login has the same lock-out as the main login. | Attacks U6, RL2; test `test_admin_login_is_also_limited`. |
| 4 | Proper authentication | Good: every view used `@login_required`. | Changed to deny-by-default: Django's `LoginRequiredMiddleware` protects every page unless a view is explicitly public (only login and sign-up). | Attacks A1–A6, R1, R2; `AccessTests`, `AuthenticationTests`. |
| 5 | Check user access | Good: edit and delete looked expenses up by id **and** owner. | Kept, and added tests for every case, including a forged `user` field in the form. | Attacks U1–U5. |
| 6 | Sanitize forms | Negative and zero amounts, dates in the year 1900 or 9999, and titles made of spaces were accepted. | Amount must be between 0.01 and 99,999,999.99; dates from 2000 up to today; titles are trimmed and required; the browser form shows the same limits. Filters on the dashboard ignore bad values. | Attacks V1–V10, C1, C2; `test_invalid_values_are_refused`, `test_bad_filter_values_are_ignored`. |
| 7 | Protect against XSS | Django escaping was on, but chart data was printed with `|safe` and there was an inline `<script>`. | All JavaScript moved to static files; chart data passed with `json_script`; a strict Content-Security-Policy blocks any injected script. | Attacks X1–X3, X5; `test_no_inline_scripts_or_styles_and_cdn_is_pinned`. |
| 8 | Rate limiting | None: unlimited password guesses. | 5 wrong passwords for a username from one IP locks it for 15 minutes (the right password is refused too while locked); one IP is also limited across usernames. | Attacks RL1, RL2; `RateLimitTests`. |
| 9 | Secure API endpoints | No API. The dashboard is the only data page. | Covered by checks 4 and 5. | Attacks A1, U4. |
| 10 | CORS settings | No CORS headers (correct). | Kept that way: no other website can read your data. | Attack CO1; `test_no_cors_header`. |
| 11 | Security headers | Django defaults only: no Content-Security-Policy; Chart.js loaded twice from a CDN with no version or integrity check; Google Fonts loaded on every page. | CSP (`default-src 'self'`, no `unsafe-inline` or `unsafe-eval`, no inline styles either), `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`, HttpOnly and SameSite cookies, and in production Secure cookies, HTTPS redirect and HSTS. Chart.js pinned to 4.4.1 with a Subresource Integrity hash. Google Fonts removed (system fonts). | Attacks H1–H5; `HeaderTests`. |
| 12 | Turn off debug mode | Debug was **on by default**, so any error showed the code and settings. | Debug is off unless `DJANGO_DEBUG=True` is set. | Attack D1. |
| 13 | Update dependencies | `Django>=5.0,<7.0`. | `Django>=6.0,<7.0` (needed for the built-in CSP and login middleware). | `pip-audit`: 0 vulnerabilities. |
| 14 | Remove unused packages | None found. | Development tools are in a separate `requirements-dev.txt`. | `requirements.txt`. |
| 15 | Check for exposed files | Not exposed. (With debug on, a `..%2f` path trick caused a server error.) | Confirmed `.env`, the database, source files and `.git` are not served. | Attacks F1–F7. |
| 16 | Secure the database | ORM only (good). | Still ORM only, no raw SQL. Added an index on (user, date) for the dashboard queries. | Attack X4; `bandit`. |
| 17 | Hash passwords properly | Django PBKDF2 hashing (good), minimum length 8. | Minimum length raised to 10; common and all-number passwords refused. | Attacks P1, P2; `test_weak_passwords_are_refused`. |
| 18 | Check git for leaked secrets | — | Searched the full Git history for keys, passwords and `.env` files: only test passwords in the tests. `.env` and the test-credentials file are in `.gitignore`. | `git log -p` search. |
| 19 | Full security audit | — | This report: code review + 49 real attacks + scanners. | `security/pentest_results.json`. |
| 20 | "Make no mistakes" | — | Not something a prompt can promise, so every fix has an automated test that fails if the problem comes back. | 33 tests, 91% coverage. |

## Bugs found and fixed (not only security)

1. **The chart added dollars and rupees together.** $20 and ₨1,000 in Food showed as "1,020". The charts now have a
   PKR / USD switch and the two currencies are never mixed.
2. **The chart was drawn twice.** The same chart code was in the page and in `script.js`, and Chart.js was loaded twice.
   Now there is one script, loaded once.
3. **The delete page always showed `$`**, even for rupee expenses. It now shows the right symbol.
4. **New expenses defaulted to USD**, so a quick rupee entry was saved as dollars. The form now picks the currency you used last (PKR for new users).
5. **Dates used UTC.** Between midnight and 5 am in Pakistan, "today" was still yesterday. The time zone is now `Asia/Karachi` (configurable).
6. **Large numbers were hard to read** (`₨783904.00`). Amounts now have thousand separators (`₨783,904.00`).
7. **No way to find old expenses.** Added search, month and category filters, and pages of 10.

## User interface changes

- New dashboard: four summary cards (total, this month vs last month in each currency, number of expenses and most frequent category).
- Interactive charts: currency switch, *By category* doughnut with the total in the middle and a clickable legend, *Last 6 months* bar chart; your choice is remembered.
- Add/edit form: category buttons with icons, a live preview of the amount, *Today / Yesterday* shortcuts.
- Toast messages after adding, editing or deleting; a clearer delete confirmation.
- Show/hide password and a password strength bar on sign-up.
- Dark mode (follows your system setting, with a switch) and a phone layout with no sideways scrolling.

## How to repeat the tests

```bash
pip install -r requirements-dev.txt
DJANGO_DEBUG=True python manage.py test                     # 33 tests
ruff check . && bandit -q -r tracker expense_manager -x tracker/tests
pip-audit -r requirements.txt

# Attack script (only against your own local copy)
python manage.py migrate
python manage.py shell < security/make_pen_env.py
DJANGO_DEBUG=False DJANGO_SECRET_KEY=local-test-key DJANGO_SECURE_COOKIES=False DJANGO_SSL_REDIRECT=False \
    python manage.py runserver 8300 --insecure
python security/pentest.py http://127.0.0.1:8300
```

## Remaining notes

- `SECURE_HSTS_PRELOAD` is off on purpose: preloading is hard to undo and only makes sense on a real domain.
- The login lock uses the in-memory cache, which is per process. With several server processes, use a shared cache such as Redis.
- The `₨` sign shows as "Rs" in some fonts; this is how those fonts draw the rupee sign.
