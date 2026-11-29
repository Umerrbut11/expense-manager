import datetime
import re

from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_http_methods

from .forms import ExpenseForm, SignUpForm
from .models import Expense
from .security import LOCKED_MESSAGE, clear_failures, is_locked, record_failure

PER_PAGE = 10
MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
CURRENCIES = [code for code, _ in Expense.CURRENCY_CHOICES]
CATEGORIES = [code for code, _ in Expense.CATEGORY_CHOICES]


def _totals(queryset):
    rows = queryset.values("currency").annotate(total=Sum("amount"), count=Count("id"))
    totals = {code: 0 for code in CURRENCIES}
    for row in rows:
        totals[row["currency"]] = row["total"]
    return totals


def _months_back(today, count):
    """First day of each of the last `count` months, oldest first."""
    year, month = today.year, today.month
    out = []
    for _ in range(count):
        out.append(datetime.date(year, month, 1))
        month -= 1
        if month == 0:
            year, month = year - 1, 12
    return list(reversed(out))


def _chart_payload(user_expenses, filtered, today):
    """Data for the two charts, kept separate per currency (dollars and rupees are never added together)."""
    by_category = {code: {cat: 0.0 for cat in CATEGORIES} for code in CURRENCIES}
    for row in filtered.values("currency", "category").annotate(total=Sum("amount")):
        by_category[row["currency"]][row["category"]] = float(row["total"])

    months = _months_back(today, 6)
    by_month = {code: [0.0] * len(months) for code in CURRENCIES}
    index = {m: i for i, m in enumerate(months)}
    recent = user_expenses.filter(date__gte=months[0]).annotate(month=TruncMonth("date"))
    for row in recent.values("currency", "month").annotate(total=Sum("amount")):
        i = index.get(row["month"])
        if i is not None:
            by_month[row["currency"]][i] = float(row["total"])

    return {
        "categories": CATEGORIES,
        "byCategory": by_category,
        "months": [m.strftime("%b") if m.month != 1 else m.strftime("%b %Y") for m in months],
        "byMonth": by_month,
        "symbols": Expense.CURRENCY_SYMBOLS,
    }


def dashboard(request):
    today = timezone.localdate()
    user_expenses = Expense.objects.filter(user=request.user)

    month = request.GET.get("month", "")
    category = request.GET.get("category", "")
    query = request.GET.get("q", "").strip()[:100]
    filtered = user_expenses
    if MONTH_RE.match(month):
        year, mon = map(int, month.split("-"))
        filtered = filtered.filter(date__year=year, date__month=mon)
    else:
        month = ""
    if category in CATEGORIES:
        filtered = filtered.filter(category=category)
    else:
        category = ""
    if query:
        filtered = filtered.filter(Q(title__icontains=query))

    this_month = user_expenses.filter(date__year=today.year, date__month=today.month)
    last_month_day = today.replace(day=1) - datetime.timedelta(days=1)
    last_month = user_expenses.filter(date__year=last_month_day.year, date__month=last_month_day.month)
    top = filtered.values("category").annotate(n=Count("id")).order_by("-n").first()

    page = Paginator(filtered, PER_PAGE).get_page(request.GET.get("page"))
    keep = request.GET.copy()
    keep.pop("page", None)

    context = {
        "page": page,
        "expenses": page.object_list,
        "total_usd": _totals(filtered)["USD"],
        "total_pkr": _totals(filtered)["PKR"],
        "month_totals": _totals(this_month),
        "last_month_totals": _totals(last_month),
        "count": filtered.count(),
        "top_category": top["category"] if top else None,
        "chart": _chart_payload(user_expenses, filtered, today),
        "categories": CATEGORIES,
        "selected": {"month": month, "category": category, "q": query},
        "filtering": bool(month or category or query),
        "querystring": keep.urlencode(),
        "has_any": user_expenses.exists(),
    }
    return render(request, "tracker/dashboard.html", context)


@require_http_methods(["GET", "POST"])
def add_expense(request):
    last = Expense.objects.filter(user=request.user).order_by("-created_at").first()
    initial = {"currency": last.currency} if last else {"currency": "PKR"}
    form = ExpenseForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        expense = form.save(commit=False)
        expense.user = request.user
        expense.save()
        messages.success(request, f"Added “{expense.title}”.")
        return redirect("dashboard")
    return render(request, "tracker/form.html", {"form": form, "title": "Add Expense"})


@require_http_methods(["GET", "POST"])
def edit_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    form = ExpenseForm(request.POST or None, instance=expense)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Updated “{expense.title}”.")
        return redirect("dashboard")
    return render(request, "tracker/form.html", {"form": form, "title": "Edit Expense", "expense": expense})


@require_http_methods(["GET", "POST"])
def delete_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == "POST":
        title = expense.title
        expense.delete()
        messages.success(request, f"Deleted “{title}”.")
        return redirect("dashboard")
    return render(request, "tracker/delete.html", {"expense": expense})


@login_not_required
@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Account created! You can now log in.")
        return redirect("login")
    return render(request, "tracker/register.html", {"form": form})


@method_decorator(login_not_required, name="dispatch")
class RateLimitedLoginView(LoginView):
    """Normal Django login plus a lock after too many wrong passwords."""

    template_name = "tracker/login.html"
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        username = request.POST.get("username", "")
        if is_locked(request, username):
            form = self.get_form()
            form.errors.clear()
            response = self.render_to_response(self.get_context_data(form=form, locked_message=LOCKED_MESSAGE))
            response.status_code = 429
            return response
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        record_failure(self.request, self.request.POST.get("username", ""))
        return super().form_invalid(form)

    def form_valid(self, form):
        clear_failures(self.request, form.get_user().get_username())
        return super().form_valid(form)
