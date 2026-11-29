"""Apply the same failed-login lock to the Django admin login page."""

from django.contrib import admin
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.decorators import login_not_required
from django.forms.utils import ErrorDict, ErrorList
from django.template.response import TemplateResponse

from tracker.security import LOCKED_MESSAGE, clear_failures, is_locked, record_failure

_original_login = admin.site.login


@login_not_required
def _guarded_login(request, extra_context=None):
    username = request.POST.get("username", "") if request.method == "POST" else ""
    if request.method == "POST" and is_locked(request, username):
        form = (admin.site.login_form or AdminAuthenticationForm)(request)
        form._errors = ErrorDict({"__all__": ErrorList([LOCKED_MESSAGE])})
        response = TemplateResponse(request, "admin/login.html", {
            **admin.site.each_context(request), "title": "Log in", "form": form,
            "app_path": request.get_full_path(), "username": request.user.get_username(),
        })
        response.status_code = 429
        return response
    response = _original_login(request, extra_context)
    if request.method == "POST":
        if request.user.is_authenticated:
            clear_failures(request, username)
        else:
            record_failure(request, username)
    return response


def protect_admin_login():
    admin.site.login = _guarded_login
