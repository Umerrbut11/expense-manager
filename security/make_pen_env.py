"""
Create test users and data for security/pentest.py (local database only):

    python manage.py shell < security/make_pen_env.py
"""
import datetime
import json
from pathlib import Path

from django.contrib.auth import get_user_model

from tracker.models import Expense

User = get_user_model()
PASSWORD = "Pen-Test-Strong-2026!"
out = {}
for name in ("pen_alice", "pen_bob", "pen_victim"):
    User.objects.filter(username=name).delete()
    User.objects.create_user(name, password=PASSWORD)
    out[name.replace("pen_", "")] = {"username": name, "password": PASSWORD}

alice = User.objects.get(username="pen_alice")
bob = User.objects.get(username="pen_bob")
day = datetime.date(2026, 11, 1)
Expense.objects.create(user=alice, title="AliceGroceriesMarker", amount=4500, currency="PKR", category="Food", date=day)
bob_expense = Expense.objects.create(user=bob, title="BobSecretRentMarker", amount=900, currency="USD",
                                     category="Housing", date=day)
out["alice"]["marker"] = "AliceGroceriesMarker"
out["bob"]["marker"] = "BobSecretRentMarker"
out["bob"]["expense_id"] = bob_expense.id
Path("security/pen_env.json").write_text(json.dumps(out, indent=2))
print("Wrote security/pen_env.json")
