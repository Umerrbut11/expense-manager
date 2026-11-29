import os
import re
import subprocess
import sys
from pathlib import Path

from django.contrib.auth.models import User
from django.test import override_settings
from django.urls import reverse

from .helpers import PASSWORD, BaseTestCase

ROOT = Path(__file__).resolve().parents[2]


class AuthenticationTests(BaseTestCase):
    def test_register_creates_account(self):
        response = self.client.post(reverse("register"), {
            "username": "carol", "password1": "Very-strong-pass-77", "password2": "Very-strong-pass-77",
        })
        self.assertRedirects(response, reverse("login"))
        carol = User.objects.get(username="carol")
        self.assertTrue(carol.password.startswith("pbkdf2_sha256$"))

    def test_weak_passwords_are_refused(self):
        for weak in ["12345678901", "Kt7#pq2Lm", "password123"]:
            with self.subTest(weak):
                self.client.post(reverse("register"), {"username": "dave", "password1": weak, "password2": weak})
                self.assertFalse(User.objects.filter(username="dave").exists())

    def test_logout_needs_post(self):
        self.login_alice()
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.client.post(reverse("logout"))
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_login_does_not_redirect_to_other_sites(self):
        response = self.client.post(reverse("login") + "?next=https://evil.example.com",
                                    {"username": "alice", "password": PASSWORD})
        self.assertNotIn("evil.example.com", response["Location"])


@override_settings(LOGIN_MAX_FAILURES=3)
class RateLimitTests(BaseTestCase):
    def test_login_locks_after_repeated_failures(self):
        for _ in range(3):
            self.client.post(reverse("login"), {"username": "alice", "password": "wrong"})
        response = self.client.post(reverse("login"), {"username": "alice", "password": PASSWORD})
        self.assertEqual(response.status_code, 429)
        self.assertContains(response, "Too many failed attempts", status_code=429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_success_clears_failures(self):
        for _ in range(2):
            self.client.post(reverse("login"), {"username": "alice", "password": "wrong"})
        self.client.post(reverse("login"), {"username": "alice", "password": PASSWORD})
        self.client.logout()
        for _ in range(2):
            self.client.post(reverse("login"), {"username": "alice", "password": "wrong"})
        response = self.client.post(reverse("login"), {"username": "alice", "password": PASSWORD})
        self.assertEqual(response.status_code, 302)

    def test_admin_login_is_also_limited(self):
        for _ in range(3):
            self.client.post("/admin/login/", {"username": "root", "password": "wrong"})
        response = self.client.post("/admin/login/", {"username": "root", "password": "wrong"})
        self.assertEqual(response.status_code, 429)


class HeaderTests(BaseTestCase):
    def test_security_headers(self):
        response = self.client.get(reverse("login"))
        csp = response["Content-Security-Policy"]
        self.assertIn("default-src 'self'", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertNotIn("unsafe-eval", csp)
        self.assertEqual(response["X-Frame-Options"], "DENY")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")

    def test_no_inline_scripts_or_styles_and_cdn_is_pinned(self):
        self.add(self.alice, 100)
        self.login_alice()
        mine = self.alice.expense_set.first()
        for url in [reverse("dashboard"), reverse("add_expense"), reverse("delete_expense", args=[mine.pk])]:
            html = self.client.get(url).content.decode()
            inline = [t for t in re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", html) if "application/json" not in t]
            self.assertEqual(inline, [], url)
            self.assertNotIn(" style=", html, url)
            self.assertNotIn("<style", html, url)
            for tag in re.findall(r"<script[^>]+src=\"https://[^\"]+\"[^>]*>", html):
                self.assertIn("integrity=", tag)

    def test_no_cors_header(self):
        self.login_alice()
        response = self.client.get(reverse("dashboard"), HTTP_ORIGIN="https://evil.example.com")
        self.assertNotIn("Access-Control-Allow-Origin", response)


class SettingsTests(BaseTestCase):
    def _run(self, env):
        code = "import django, os; os.environ['DJANGO_SETTINGS_MODULE']='expense_manager.settings'; django.setup(); " \
               "from django.conf import settings; print(settings.DEBUG)"
        clean = {k: v for k, v in os.environ.items() if not k.startswith("DJANGO_")}
        return subprocess.run([sys.executable, "-c", code], cwd=ROOT, env={**clean, **env},  # noqa: S603
                              capture_output=True, text=True, timeout=60)

    def test_debug_is_off_by_default_and_needs_a_secret_key(self):
        if (ROOT / ".env").exists():
            self.skipTest("a local .env file is present")
        result = self._run({})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY", result.stderr)

    def test_runs_with_a_secret_key(self):
        result = self._run({"DJANGO_SECRET_KEY": "test-key"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "False")
