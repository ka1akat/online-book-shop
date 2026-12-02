"""Защита входа: блокировка после неудачных попыток и лимит запросов на сброс пароля.

Счётчики лежат в кэше Django. Важное ограничение: по умолчанию это память одного процесса
сервера. Если на сервере несколько процессов, у каждого счётчик свой, и защита мягче.
(Надёжнее общий кэш, например база данных или Redis; для учебного проекта хватает этого.)
"""

import hashlib
import math
import time

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse

TOO_MANY_LOGINS = "Too many failed attempts. Please try again in a few minutes."
TOO_MANY_REQUESTS = "Too many requests. Please try again later."

# (максимум попыток на одну почту, максимум на один адрес) и окно в секундах
LIMITS = {
    "login": (settings.LOGIN_MAX_FAILURES, 30, settings.LOGIN_LOCK_MINUTES * 60),
    "reset": (3, 10, 60 * 60),
    "reset-confirm": (20, 40, 60 * 60),
}


def client_ip(request):
    """Адрес посетителя. За прокси Render реальный адрес идёт первым в X-Forwarded-For."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def _key(scope, kind, value):
    digest = hashlib.sha256(f"{value}".lower().encode()).hexdigest()[:32]
    return f"security:{scope}:{kind}:{digest}"


def _count(scope, kind, value):
    data = cache.get(_key(scope, kind, value))
    return data["count"] if data else 0


def _retry_after(scope, kind, value, window):
    data = cache.get(_key(scope, kind, value))
    if not data:
        return 0
    return max(0, math.ceil(data["first"] + window - time.time()))


def register_attempt(scope, email="", ip=""):
    """Считает одну попытку (неудачный вход или запрос на сброс) по почте и по адресу."""
    _, _, window = LIMITS[scope]
    for kind, value in (("email", email), ("ip", ip)):
        if not value:
            continue
        key = _key(scope, kind, value)
        data = cache.get(key) or {"count": 0, "first": time.time()}
        data["count"] += 1
        remaining = max(1, int(data["first"] + window - time.time()))
        cache.set(key, data, timeout=remaining)


def lock_seconds(scope, email="", ip=""):
    """Сколько секунд ещё ждать, если лимит исчерпан. 0, если можно пробовать."""
    max_email, max_ip, window = LIMITS[scope]
    wait = 0
    if email and _count(scope, "email", email) >= max_email:
        wait = max(wait, _retry_after(scope, "email", email, window))
    if ip and _count(scope, "ip", ip) >= max_ip:
        wait = max(wait, _retry_after(scope, "ip", ip, window))
    return wait


def clear_attempts(scope, email=""):
    """После удачного входа счётчик по почте обнуляется."""
    if email:
        cache.delete(_key(scope, "email", email))


# ---- Django-админка: считаем неудачные входы через стандартные сигналы ----

def on_login_failed(sender, credentials, request=None, **kwargs):
    username = (credentials or {}).get("username") or ""
    register_attempt("login", email=username, ip=client_ip(request) if request else "")


def on_login_success(sender, request, user, **kwargs):
    clear_attempts("login", user.get_username())


class AdminLoginLockMiddleware:
    """Не пускает к проверке пароля на странице входа в админку, пока действует блокировка."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "POST" and request.path.rstrip("/").endswith("/admin/login"):
            username = request.POST.get("username", "")
            wait = lock_seconds("login", username, client_ip(request))
            if wait:
                response = HttpResponse(TOO_MANY_LOGINS, status=429, content_type="text/plain")
                response["Retry-After"] = str(wait)
                return response
        return self.get_response(request)
