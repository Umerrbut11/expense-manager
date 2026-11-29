import datetime

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from tracker.models import Expense

PASSWORD = "Strong-pass-123"


class BaseTestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.alice = User.objects.create_user("alice", password=PASSWORD)
        self.bob = User.objects.create_user("bob", password=PASSWORD)
        self.today = timezone.localdate()

    def add(self, user, amount, currency="PKR", category="Food", date=None, title="Item"):
        return Expense.objects.create(user=user, title=title, amount=amount, currency=currency, category=category,
                                      date=date or self.today)

    def login_alice(self):
        self.client.login(username="alice", password=PASSWORD)

    def form_data(self, **overrides):
        data = {"title": "Bus pass", "amount": "2500", "currency": "PKR", "category": "Transport",
                "date": self.today.isoformat()}
        data.update(overrides)
        return data

    def days_ago(self, n):
        return self.today - datetime.timedelta(days=n)
