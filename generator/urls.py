from django.urls import path
from . import views

urlpatterns = [
    path("", views.landing, name="landing"),
    path("login/", views.login_view, name="login"),
    path("login/", views.login_view, name="login_page"),
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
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
