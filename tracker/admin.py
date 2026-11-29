from django.contrib import admin

from .models import Expense


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "amount", "currency", "category", "date")
    list_filter = ("currency", "category")
    search_fields = ("title", "user__username")
