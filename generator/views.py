from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from datetime import timedelta
from pathlib import Path
from uuid import uuid4
import logging

from django.conf import settings
from django.db import transaction
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.db.models import Q
from django.core.paginator import Paginator
from django.contrib import messages
from PIL import Image, ImageOps

from .forms import ProductForm
from .models import Project, Design
from .label_service import _artwork
from .forms import RegisterForm

from .comfyui_service import generate_packaging


def login_view(request):
    if request.user.is_authenticated:
        return redirect("admin_dashboard" if request.user.is_staff else "dashboard")

    error = None

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect("admin_dashboard" if request.user.is_staff else "dashboard")

        error = "Username atau password salah."

    return render(request, "generator/login.html", {"error": error})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("admin_dashboard" if request.user.is_staff else "dashboard")

    form = RegisterForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("login")

    return render(request, "generator/register.html", {"form": form})


def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("landing")

    return render(request, "generator/logout.html")


THEMES = [
    ("Minimalis", "Bersih dan sederhana"),
    ("Modern", "Berani dan kontemporer"),
    ("Premium", "Elegan dan berkelas"),
    ("Natural", "Organik dan lembut"),
]
BOX_NAMES = ["Kotak tinggi", "Kotak horizontal", "Kotak kubus", "Kotak bergagang"]
member = login_required(login_url="login")


def landing(request):
    return render(request, "generator/landing.html")


def owned(request, pk):
    return get_object_or_404(Project, owner=request.user, pk=pk)


@member
def dashboard(request):
    if request.user.is_staff:
        return redirect("admin_dashboard")
    projects = Project.objects.filter(owner=request.user)
    return render(request, "generator/dashboard.html", {"projects": projects[:4]})


@member
def home(request):
    form = ProductForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        return redirect("theme", project.pk)
    return render(request, "generator/product.html", {"form": form})


@member
def theme(request, pk):
    project = owned(request, pk)
    if project.status != "draft":
        return redirect("project", pk)
    if request.method == "POST" and request.POST.get("theme") in dict(THEMES):
        Project.objects.filter(pk=pk, status="draft").update(
            theme=request.POST["theme"], status="ready"
        )
        return redirect("project", pk)
    return render(
        request, "generator/theme.html", {"project": project, "themes": THEMES}
    )


@member
def project_view(request, pk):
    project = owned(request, pk)
    if project.status == "draft":
        return redirect("theme", pk)
    # A stopped development server may leave an interrupted render behind.
    if project.status == "working" and project.updated < timezone.now() - timedelta(
        hours=1
    ):
        Project.objects.filter(pk=pk, status="working", updated=project.updated).update(
            status="failed"
        )
        project.refresh_from_db()
    page = "results" if project.status == "done" else "processing"
    return render(request, f"generator/{page}.html", {"project": project})


def render_designs(project):
    images = []
    if project.output in {"both", "packaging"}:
        result = generate_packaging(
            project.product_name,
            project.description,
            project.theme,
            project.packaging_type,
            product_image_path=project.photo.path,
            palette_offset=project.variation,
        )
        if len(result["images"]) != 4:
            raise RuntimeError("Empat variasi kemasan belum lengkap.")
        for index, url in enumerate(result["images"]):
            title = (
                BOX_NAMES[index]
                if project.packaging_type in {"box", "box_ai"}
                else f"Kemasan {index + 1}"
            )
            images.append(("Kemasan", title, url.removeprefix(settings.MEDIA_URL)))
    if project.output in {"both", "label"}:
        folder = Path(settings.MEDIA_ROOT) / "generated"
        folder.mkdir(parents=True, exist_ok=True)
        with Image.open(project.photo.path) as source:
            photo = ImageOps.exif_transpose(source).convert("RGB")
            for index in range(4):
                label = _artwork(
                    project.product_name,
                    project.description,
                    project.theme,
                    photo,
                    index,
                    palette_offset=project.variation,
                )
                name = f"label_{uuid4().hex}.png"
                label.save(folder / name)
                images.append(("Label", f"Label {index + 1}", f"generated/{name}"))
    return images


@member
@require_POST
def generate(request, pk):
    project = owned(request, pk)
    started = timezone.now()
    claimed = Project.objects.filter(pk=pk, status__in=["ready", "failed"]).update(
        status="working", updated=started
    )
    if claimed:
        try:
            images = render_designs(project)
            with transaction.atomic():
                completed = Project.objects.filter(
                    pk=pk, status="working", updated=started
                ).update(status="done", updated=timezone.now())
                if completed:
                    Design.objects.bulk_create(
                        [
                            Design(project=project, kind=k, title=t, image=p)
                            for k, t, p in images
                        ]
                    )
        except Exception:
            logging.getLogger(__name__).exception(
                "Generation failed for project %s", pk
            )
            Project.objects.filter(pk=pk, updated=started).update(status="failed")
    return redirect("project", pk)


@member
@require_POST
def regenerate(request, pk):
    project = owned(request, pk)
    if project.status != "done":
        return redirect("project", pk)
    project.variation += 1
    project.pk = None
    project.saved = False
    project.status = "ready"
    project.updated = timezone.now()
    project.save()
    return redirect("project", project.pk)


@member
def collection(request):
    projects = Project.objects.filter(owner=request.user)
    saved = request.GET.get("filter") == "saved"
    return render(
        request,
        "generator/collection.html",
        {
            "projects": projects.filter(saved=True) if saved else projects,
            "saved": saved,
        },
    )


@member
@require_POST
def bookmark(request, pk):
    Project.objects.filter(owner=request.user, pk=pk, status="done").update(
        saved=request.POST.get("save") == "yes"
    )
    return redirect("project", pk)


@member
def preview(request, pk, download=False):
    design = get_object_or_404(
        Design.objects.select_related("project"), pk=pk, project__owner=request.user
    )
    if download:
        return FileResponse(
            design.image.open("rb"), as_attachment=True, filename=f"{design.title}.png"
        )
    return render(
        request, "generator/preview.html", {"design": design, "project": design.project}
    )


@member
def profile(request):
    if request.method == "POST":
        request.user.first_name = request.POST.get("name", "").strip()[:150]
        request.user.save(update_fields=["first_name"])
        return redirect("profile")
    return render(request, "generator/profile.html")


@member
def uploaded_media(request, path):
    """Serve workspace media only to its owner in the local Django app."""
    if path.startswith("generated/"):
        item = get_object_or_404(
            Design.objects.filter(project__owner=request.user, image=path)[:1]
        )
        field = item.image
    else:
        item = get_object_or_404(
            Project.objects.filter(owner=request.user, photo=path)[:1]
        )
        field = item.photo
    return FileResponse(field.open("rb"))



@staff_member_required(login_url="login")
def admin_dashboard(request):
    User = get_user_model()

    # STATISTIK PENGGUNA
    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    inactive_users = User.objects.filter(is_active=False).count()

    # STATISTIK PRODUK
    total_products = Project.objects.count()
    completed_products = Project.objects.filter(status="done").count()
    processing_products = Project.objects.filter(status="working").count()

    # STATISTIK DESAIN
    total_designs = Design.objects.count()

    # PRODUK TERBARU
    recent_products = (
        Project.objects
        .select_related("owner")
        .order_by("-updated")[:5]
    )

    # DESAIN TERBARU
    recent_designs = (
        Design.objects
        .select_related("project", "project__owner")
        .order_by("-pk")[:5]
    )

    context = {
        "active_page": "dashboard",
        "total_users": total_users,
        "active_users": active_users,
        "inactive_users": inactive_users,
        "total_products": total_products,
        "completed_products": completed_products,
        "processing_products": processing_products,
        "total_designs": total_designs,
        "recent_products": recent_products,
        "recent_designs": recent_designs,
    }

    return render(
        request,
        "generator/admin/dashboard.html",
        context
    )



# ==========================================
# MANAGE USERS
# ==========================================

@staff_member_required(login_url="login")
def manage_users(request):

    User = get_user_model()

    # USER STATISTICS
    total_users = User.objects.count()

    active_users = User.objects.filter(
        is_active=True
    ).count()

    inactive_users = User.objects.filter(
        is_active=False
    ).count()

    # GET ALL USERS
    users = User.objects.all()

    # SEARCH
    search = request.GET.get("search", "").strip()

    if search:
        users = users.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search)
        )

    # ROLE FILTER
    selected_role = request.GET.get("role", "all")

    if selected_role == "superadmin":
        users = users.filter(is_superuser=True)

    elif selected_role == "admin":
        users = users.filter(
            is_staff=True,
            is_superuser=False
        )

    elif selected_role == "user":
        users = users.filter(
            is_staff=False,
            is_superuser=False
        )

    # STATUS FILTER
    selected_status = request.GET.get("status", "all")

    if selected_status == "active":
        users = users.filter(is_active=True)

    elif selected_status == "inactive":
        users = users.filter(is_active=False)

    # SORTING
    selected_sort = request.GET.get("sort", "newest")

    sort_options = {
        "newest": "-date_joined",
        "oldest": "date_joined",
        "name_asc": "username",
        "name_desc": "-username",
    }

    users = users.order_by(
        sort_options.get(selected_sort, "-date_joined"),
        "pk"
    )

    # FILTERED USER COUNT
    filtered_count = users.count()

    # PAGINATION
    paginator = Paginator(users, 10)

    page_number = request.GET.get("page")

    users = paginator.get_page(page_number)

    # CONTEXT
    context = {
        "active_page": "users",

        "users": users,

        "total_users": total_users,
        "active_users": active_users,
        "inactive_users": inactive_users,

        "filtered_count": filtered_count,

        "search": search,
        "selected_role": selected_role,
        "selected_status": selected_status,
        "selected_sort": selected_sort,
    }

    return render(
        request,
        "generator/admin/users.html",
        context
    )


# ==========================================
# ACTIVATE / DEACTIVATE USER
# ==========================================

@staff_member_required(login_url="login")
@require_POST
def toggle_user_status(request, pk):

    User = get_user_model()

    target_user = get_object_or_404(
        User,
        pk=pk
    )

    # PROTECT CURRENT ADMIN
    if target_user.pk == request.user.pk:

        messages.error(
            request,
            "Kamu tidak dapat menonaktifkan akun sendiri."
        )

        return redirect("manage_users")

    # PROTECT SUPERUSER
    if target_user.is_superuser:

        messages.error(
            request,
            "Super Admin tidak dapat dinonaktifkan melalui halaman ini."
        )

        return redirect("manage_users")

    # STAFF PROTECTION
    if target_user.is_staff and not request.user.is_superuser:

        messages.error(
            request,
            "Kamu tidak memiliki izin mengubah akun administrator."
        )

        return redirect("manage_users")

    action = request.POST.get("action")

    if action == "activate":

        target_user.is_active = True

        target_user.save(
            update_fields=["is_active"]
        )

        messages.success(
            request,
            f"Akun {target_user.username} berhasil diaktifkan."
        )

    elif action == "deactivate":

        target_user.is_active = False

        target_user.save(
            update_fields=["is_active"]
        )

        messages.success(
            request,
            f"Akun {target_user.username} berhasil dinonaktifkan."
        )

    else:

        messages.error(
            request,
            "Permintaan tidak valid."
        )

    return redirect("manage_users")


# ==========================================
# DELETE USER
# ==========================================

@staff_member_required(login_url="login")
@require_POST
def delete_user(request, pk):

    User = get_user_model()

    target_user = get_object_or_404(
        User,
        pk=pk
    )

    # PROTECT CURRENT ADMIN
    if target_user.pk == request.user.pk:

        messages.error(
            request,
            "Kamu tidak dapat menghapus akun sendiri."
        )

        return redirect("manage_users")

    # PROTECT SUPERUSER
    if target_user.is_superuser:

        messages.error(
            request,
            "Super Admin tidak dapat dihapus melalui halaman ini."
        )

        return redirect("manage_users")

    # STAFF PROTECTION
    if target_user.is_staff and not request.user.is_superuser:

        messages.error(
            request,
            "Kamu tidak memiliki izin menghapus akun administrator."
        )

        return redirect("manage_users")

    username = target_user.username

    target_user.delete()

    messages.success(
        request,
        f"Akun {username} berhasil dihapus."
    )

    return redirect("manage_users")


# ==============================
# PRODUCTS & DESIGNS
# ==============================

@staff_member_required(login_url="login")
def products(request):
    return render(
        request,
        "generator/admin/products.html", {"active_page": "products"}
    )

# ==============================
# ACTIVITY LOG
# ==============================

@staff_member_required(login_url="login")
def activity_log(request):
    return render(
        request,
        "generator/admin/activity_log.html",
        {"active_page": "activity"}
    )
