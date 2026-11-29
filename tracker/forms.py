import datetime

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone

from .models import Expense

EARLIEST_DATE = datetime.date(2000, 1, 1)


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["title", "amount", "currency", "category", "date"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g. Groceries", "maxlength": 200, "autofocus": True}),
            "amount": forms.NumberInput(attrs={"min": "0.01", "step": "0.01", "placeholder": "0.00"}),
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        today = timezone.localdate()
        self.fields["date"].widget.attrs.update({"min": EARLIEST_DATE.isoformat(), "max": today.isoformat()})
        if not self.instance.pk and not self.is_bound:
            self.initial.setdefault("date", today)

    def clean_title(self):
        title = " ".join(self.cleaned_data["title"].split())
        if not title:
            raise forms.ValidationError("Please enter a title.")
        return title

    def clean_date(self):
        date = self.cleaned_data["date"]
        if date > timezone.localdate():
            raise forms.ValidationError("The date cannot be in the future.")
        if date < EARLIEST_DATE:
            raise forms.ValidationError("Please enter a date from the year 2000 onwards.")
        return date


class SignUpForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = ("username",)
