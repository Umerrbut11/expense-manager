from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

MIN_AMOUNT = Decimal("0.01")
MAX_AMOUNT = Decimal("99999999.99")


class Expense(models.Model):
    CATEGORY_CHOICES = [
        ("Food", "Food"),
        ("Transport", "Transport"),
        ("Utilities", "Utilities"),
        ("Entertainment", "Entertainment"),
        ("Housing", "Housing"),
        ("Other", "Other"),
    ]

    CURRENCY_CHOICES = [
        ("USD", "$ (USD)"),
        ("PKR", "₨ (PKR)"),
    ]
    CURRENCY_SYMBOLS = {"USD": "$", "PKR": "₨"}

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    amount = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(MIN_AMOUNT), MaxValueValidator(MAX_AMOUNT)]
    )
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default="USD")
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        indexes = [models.Index(fields=["user", "date"])]

    def __str__(self):
        return f"{self.title} ({self.currency} {self.amount})"

    @property
    def symbol(self):
        return self.CURRENCY_SYMBOLS.get(self.currency, "")
