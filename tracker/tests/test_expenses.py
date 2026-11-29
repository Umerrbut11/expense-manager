import datetime
from decimal import Decimal

from django.urls import reverse

from tracker.models import Expense

from .helpers import BaseTestCase


class AccessTests(BaseTestCase):
    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(response, reverse("login") + "?next=/")

    def test_every_page_requires_login(self):
        mine = self.add(self.alice, 100)
        for url in [reverse("add_expense"), reverse("edit_expense", args=[mine.pk]), reverse("delete_expense", args=[mine.pk])]:
            self.assertEqual(self.client.get(url).status_code, 302, url)

    def test_cannot_edit_or_delete_another_users_expense(self):
        theirs = self.add(self.bob, 300)
        self.login_alice()
        self.assertEqual(self.client.get(reverse("edit_expense", args=[theirs.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("edit_expense", args=[theirs.pk]), self.form_data()).status_code, 404)
        self.assertEqual(self.client.post(reverse("delete_expense", args=[theirs.pk])).status_code, 404)
        self.assertTrue(Expense.objects.filter(pk=theirs.pk, title="Item").exists())

    def test_extra_user_field_is_ignored(self):
        self.login_alice()
        self.client.post(reverse("add_expense"), self.form_data(user=self.bob.pk))
        self.assertEqual(Expense.objects.get().user, self.alice)

    def test_delete_needs_post(self):
        mine = self.add(self.alice, 300)
        self.login_alice()
        self.client.get(reverse("delete_expense", args=[mine.pk]))
        self.assertTrue(Expense.objects.filter(pk=mine.pk).exists())
        self.client.post(reverse("delete_expense", args=[mine.pk]))
        self.assertFalse(Expense.objects.filter(pk=mine.pk).exists())


class DashboardTests(BaseTestCase):
    def test_shows_only_own_expenses_and_separate_totals(self):
        self.add(self.alice, 1000)
        self.add(self.alice, 500)
        self.add(self.alice, 20, currency="USD")
        self.add(self.bob, 9999)
        self.login_alice()
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.context["total_pkr"], 1500)
        self.assertEqual(response.context["total_usd"], 20)
        self.assertEqual(response.context["count"], 3)

    def test_chart_keeps_currencies_apart(self):
        self.add(self.alice, 1000, category="Food")
        self.add(self.alice, 30, currency="USD", category="Food")
        self.login_alice()
        chart = self.client.get(reverse("dashboard")).context["chart"]
        self.assertEqual(chart["byCategory"]["PKR"]["Food"], 1000.0)
        self.assertEqual(chart["byCategory"]["USD"]["Food"], 30.0)
        self.assertEqual(chart["byMonth"]["PKR"][-1], 1000.0)
        self.assertEqual(len(chart["months"]), 6)

    def test_this_month_totals(self):
        self.add(self.alice, 700)
        self.add(self.alice, 300, date=self.today.replace(day=1) - datetime.timedelta(days=3))
        self.login_alice()
        context = self.client.get(reverse("dashboard")).context
        self.assertEqual(context["month_totals"]["PKR"], 700)
        self.assertEqual(context["last_month_totals"]["PKR"], 300)

    def test_filters(self):
        self.add(self.alice, 100, category="Food", title="Lunch")
        self.add(self.alice, 200, category="Transport", title="Taxi")
        self.add(self.alice, 400, category="Food", title="Dinner", date=datetime.date(2025, 3, 10))
        self.login_alice()
        url = reverse("dashboard")
        self.assertEqual(self.client.get(url, {"category": "Food"}).context["count"], 2)
        self.assertEqual(self.client.get(url, {"q": "tax"}).context["count"], 1)
        self.assertEqual(self.client.get(url, {"month": "2025-03"}).context["total_pkr"], 400)

    def test_bad_filter_values_are_ignored(self):
        self.add(self.alice, 100)
        self.login_alice()
        response = self.client.get(reverse("dashboard"), {"month": "2025-13' OR 1=1", "category": "<script>", "page": "abc"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["count"], 1)
        self.assertNotContains(response, "<script>")

    def test_pagination(self):
        for i in range(25):
            self.add(self.alice, i + 1)
        self.login_alice()
        response = self.client.get(reverse("dashboard"), {"page": 3})
        self.assertEqual(len(response.context["expenses"]), 5)
        self.assertContains(response, "Page 3 of 3")

    def test_title_is_escaped(self):
        self.add(self.alice, 5, title="<script>alert(1)</script>")
        self.login_alice()
        response = self.client.get(reverse("dashboard"))
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;")

    def test_amounts_have_thousand_separators(self):
        self.add(self.alice, Decimal("1234567.50"))
        self.login_alice()
        self.assertContains(self.client.get(reverse("dashboard")), "1,234,567.50")


class FormTests(BaseTestCase):
    def test_add_expense_with_currency(self):
        self.login_alice()
        response = self.client.post(reverse("add_expense"), self.form_data())
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(Expense.objects.get(user=self.alice).currency, "PKR")

    def test_success_message(self):
        self.login_alice()
        response = self.client.post(reverse("add_expense"), self.form_data(), follow=True)
        self.assertContains(response, "Added")

    def test_edit_own_expense(self):
        mine = self.add(self.alice, 10)
        self.login_alice()
        self.client.post(reverse("edit_expense", args=[mine.pk]), self.form_data(title="Changed", amount="99"))
        mine.refresh_from_db()
        self.assertEqual((mine.title, mine.amount), ("Changed", Decimal("99")))

    def test_invalid_values_are_refused(self):
        self.login_alice()
        future = (self.today + datetime.timedelta(days=1)).isoformat()
        cases = {
            "negative": {"amount": "-500"}, "zero": {"amount": "0"}, "nan": {"amount": "NaN"},
            "huge": {"amount": "1000000000000"}, "currency": {"currency": "BTC"}, "category": {"category": "Hacked"},
            "future": {"date": future}, "too old": {"date": "1999-12-31"}, "blank title": {"title": "   "},
            "long title": {"title": "x" * 201},
        }
        for name, change in cases.items():
            with self.subTest(name):
                response = self.client.post(reverse("add_expense"), self.form_data(**change))
                self.assertEqual(response.status_code, 200)
        self.assertFalse(Expense.objects.exists())

    def test_currency_defaults_to_the_last_one_used(self):
        self.login_alice()
        self.assertEqual(self.client.get(reverse("add_expense")).context["form"]["currency"].value(), "PKR")
        self.add(self.alice, 5, currency="USD")
        self.assertEqual(self.client.get(reverse("add_expense")).context["form"]["currency"].value(), "USD")

    def test_title_spaces_are_tidied(self):
        self.login_alice()
        self.client.post(reverse("add_expense"), self.form_data(title="  Weekly   groceries "))
        self.assertEqual(Expense.objects.get().title, "Weekly groceries")

    def test_today_and_smallest_amount_are_allowed(self):
        self.login_alice()
        self.client.post(reverse("add_expense"), self.form_data(amount="0.01"))
        self.assertEqual(Expense.objects.count(), 1)

    def test_delete_page_shows_the_right_currency(self):
        mine = self.add(self.alice, 2500, currency="PKR")
        self.login_alice()
        response = self.client.get(reverse("delete_expense", args=[mine.pk]))
        self.assertContains(response, "₨2,500.00")
        self.assertNotContains(response, "$2,500")
