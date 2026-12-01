from django.urls import path
from . import views

urlpatterns = [
    # LOGIN
    path("", views.login_view, name="login"),
    path("login/", views.login_view, name="login_page"),

    # REGISTER & LOGOUT
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),

    # USER DASHBOARD
    path("dashboard/", views.dashboard, name="dashboard"),

    # ADMIN DASHBOARD
    path(
        "admin-dashboard/",
        views.admin_dashboard,
        name="admin_dashboard"
    ),

    # MANAGE USERS
    path(
        "admin-dashboard/users/",
        views.manage_users,
        name="manage_users"
    ),

    # AI GENERATOR
    path("buat-desain/", views.home, name="home"),
]