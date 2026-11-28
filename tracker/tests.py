import datetime

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Expense


class ExpenseTrackerTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password="Strong-pass-123")
        self.bob = User.objects.create_user("bob", password="Strong-pass-123")
        self.today = datetime.date(2026, 11, 20)

    def add(self, user, amount, currency="PKR", category="Food"):
        return Expense.objects.create(
            user=user, title="Item", amount=amount, currency=currency, category=category, date=self.today
        )

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(response, reverse("login") + "?next=/")

    def test_dashboard_shows_only_own_expenses_and_totals(self):
        self.add(self.alice, 1000)
        self.add(self.alice, 500)
        self.add(self.alice, 20, currency="USD")
        self.add(self.bob, 9999)
        self.client.login(username="alice", password="Strong-pass-123")
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.context["total_pkr"], 1500)
        self.assertEqual(response.context["total_usd"], 20)
        self.assertEqual(len(response.context["expenses"]), 3)

    def test_add_expense_with_currency(self):
        self.client.login(username="alice", password="Strong-pass-123")
        response = self.client.post(reverse("add_expense"), {
            "title": "Bus pass", "amount": "2500", "currency": "PKR", "category": "Transport", "date": "2026-11-20",
        })
        self.assertRedirects(response, reverse("dashboard"))
        expense = Expense.objects.get(user=self.alice)
        self.assertEqual(expense.currency, "PKR")

    def test_cannot_edit_or_delete_another_users_expense(self):
        theirs = self.add(self.bob, 300)
        self.client.login(username="alice", password="Strong-pass-123")
        self.assertEqual(self.client.get(reverse("edit_expense", args=[theirs.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("delete_expense", args=[theirs.pk])).status_code, 404)
        self.assertTrue(Expense.objects.filter(pk=theirs.pk).exists())

    def test_delete_own_expense(self):
        mine = self.add(self.alice, 300)
        self.client.login(username="alice", password="Strong-pass-123")
        self.client.post(reverse("delete_expense", args=[mine.pk]))
        self.assertFalse(Expense.objects.filter(pk=mine.pk).exists())

    def test_register_creates_account(self):
        response = self.client.post(reverse("register"), {
            "username": "carol", "password1": "Very-strong-pass-77", "password2": "Very-strong-pass-77",
        })
        self.assertRedirects(response, reverse("login"))
        self.assertTrue(User.objects.filter(username="carol").exists())
