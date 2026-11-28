# Expense Manager

A Django web app for tracking personal spending. Each user signs up, records expenses in
US dollars or Pakistani rupees, and sees their totals and a spending-by-category chart.

![Dashboard](docs/dashboard.png)

## Features

- **Accounts:** sign up, log in and log out (Django authentication).
- **Private data:** every user sees and edits only their own expenses.
- **Add, edit and delete expenses** with a title, amount, currency, category and date.
- **Two currencies:** separate totals for USD and PKR.
- **Categories:** Food, Transport, Utilities, Entertainment, Housing and Other.
- **Spending chart:** a Chart.js doughnut chart of spending by category.

## Tech stack

Python · Django · JavaScript · Chart.js · HTML · CSS · SQLite

## Run it locally

```bash
python -m venv venv
venv\Scripts\activate            # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/, click **Register**, and create an account.

Settings can be changed with environment variables: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`
and `DJANGO_ALLOWED_HOSTS`.

## Tests

```bash
python manage.py test
```

The tests check that you must log in, that totals are correct per currency, that users
cannot see, edit or delete each other's expenses, and that sign-up works.

## License

MIT. See [LICENSE](LICENSE).
