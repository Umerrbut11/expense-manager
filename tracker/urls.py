from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("add/", views.add_expense, name="add_expense"),
    path("edit/<int:pk>/", views.edit_expense, name="edit_expense"),
    path("delete/<int:pk>/", views.delete_expense, name="delete_expense"),
    path("register/", views.register, name="register"),
    path("login/", views.RateLimitedLoginView.as_view(), name="login"),
    # LogoutView accepts POST only, so a link or image on another site cannot log you out.
    path("logout/", auth_views.LogoutView.as_view(next_page="login"), name="logout"),
]
