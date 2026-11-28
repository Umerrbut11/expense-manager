from django import forms
from .models import Expense

class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['title', 'amount', 'currency', 'category', 'date']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}), # This makes the calendar appear
        }