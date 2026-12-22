
from django.urls import path
from . import views

urlpatterns = [
    path("", views.landing, name="landing"),
    path("login/", views.login_view, name="login"),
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
    path(
    "admin-dashboard/users/<int:pk>/toggle-status/",
    views.toggle_user_status,
    name="toggle_user_status"
    ),
    path(
    "admin-dashboard/users/<int:pk>/delete/",
    views.delete_user,
    name="delete_user"
    ),

    # PRODUCTS & DESIGNS
    path(
        "admin-dashboard/products/",
        views.products,
        name="products"
    ),

     # ACTIVITY LOG
    path(
        "admin-dashboard/activity-log/",
        views.activity_log,
        name="activity_log"
    ),

    # AI GENERATOR
    path("buat-desain/", views.home, name="home"),
    path("proyek/<int:pk>/tema/", views.theme, name="theme"),
    path("proyek/<int:pk>/", views.project_view, name="project"),
    path("proyek/<int:pk>/generate/", views.generate, name="generate"),
    path("proyek/<int:pk>/regenerate/", views.regenerate, name="regenerate"),
    path("proyek/<int:pk>/simpan/", views.bookmark, name="bookmark"),
    path("hasil/", views.collection, name="collection"),
    path("desain/<int:pk>/", views.preview, name="preview"),
    path("desain/<int:pk>/png/", views.preview, {"download": True}, name="download"),
    path("media/<path:path>", views.uploaded_media, name="workspace_media"),
    path("pengaturan/", views.profile, name="profile"),
]
