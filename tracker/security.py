"""
Login protection (rate limiting).

After LOGIN_MAX_FAILURES wrong passwords for the same username from the same IP address,
that pair is locked for LOGIN_LOCKOUT_SECONDS. The IP alone is also limited, so one
attacker cannot try many usernames.
"""

import hashlib

from django.conf import settings
from django.core.cache import cache

IP_LIMIT_MULTIPLIER = 4
LOCKED_MESSAGE = "Too many failed attempts. Please wait 15 minutes and try again."


def client_ip(request) -> str:
    # REMOTE_ADDR only: X-Forwarded-For can be faked by the client unless a trusted proxy sets it.
    return request.META.get("REMOTE_ADDR", "unknown")


def _key(kind: str, value: str) -> str:
    return "login-fail:" + kind + ":" + hashlib.sha256(value.encode()).hexdigest()


def _keys(request, username: str):
    ip = client_ip(request)
    return _key("user", f"{ip}|{(username or '').strip().lower()}"), _key("ip", ip)


def is_locked(request, username: str) -> bool:
    user_key, ip_key = _keys(request, username)
    limit = settings.LOGIN_MAX_FAILURES
    return cache.get(user_key, 0) >= limit or cache.get(ip_key, 0) >= limit * IP_LIMIT_MULTIPLIER


def record_failure(request, username: str) -> None:
    for key in _keys(request, username):
        cache.add(key, 0, settings.LOGIN_LOCKOUT_SECONDS)
        try:
            cache.incr(key)
        except ValueError:
            cache.set(key, 1, settings.LOGIN_LOCKOUT_SECONDS)


def clear_failures(request, username: str) -> None:
    cache.delete(_keys(request, username)[0])
