from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.db.models import Sum
from .models import Expense
from .forms import ExpenseForm
import json

@login_required
def dashboard(request):
    # Get all expenses for the current user
    expenses = Expense.objects.filter(user=request.user)
    
    # CALCULATE SEPARATE TOTALS
    total_usd = expenses.filter(currency='USD').aggregate(Sum('amount'))['amount__sum'] or 0
    total_pkr = expenses.filter(currency='PKR').aggregate(Sum('amount'))['amount__sum'] or 0
    
    # GROUP BY CATEGORY FOR ANALYTICS (Combines all for the chart)
    category_data = expenses.values('category').annotate(sum=Sum('amount'))
    chart_labels = [item['category'] for item in category_data]
    chart_data = [float(item['sum']) for item in category_data]

    context = {
        'expenses': expenses,
        'total_usd': total_usd,
        'total_pkr': total_pkr,
        'chart_labels': json.dumps(chart_labels),
        'chart_data': json.dumps(chart_data),
    }
    return render(request, 'tracker/dashboard.html', context)

@login_required
def add_expense(request):
    if request.method == 'POST':
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.user = request.user
            expense.save()
            return redirect('dashboard')
    else:
        form = ExpenseForm()
    return render(request, 'tracker/form.html', {'form': form, 'title': 'Add Expense'})

@login_required
def edit_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            form.save()
            return redirect('dashboard')
    else:
        form = ExpenseForm(instance=expense)
    return render(request, 'tracker/form.html', {'form': form, 'title': 'Edit Expense'})

@login_required
def delete_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == 'POST':
        expense.delete()
        return redirect('dashboard')
    return render(request, 'tracker/delete.html', {'expense': expense})

def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account created! You can now log in.')
            return redirect('login')
    else:
        form = UserCreationForm()
    return render(request, 'tracker/register.html', {'form': form})