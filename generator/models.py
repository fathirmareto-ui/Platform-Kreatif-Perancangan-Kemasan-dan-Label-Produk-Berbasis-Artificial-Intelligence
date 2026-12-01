from django.conf import settings
from django.db import models
from django.utils import timezone


class Project(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    product_name = models.CharField(max_length=100)
    description = models.TextField(max_length=1000)
    photo = models.ImageField(upload_to="uploads/%Y/%m/")
    product_type = models.CharField(max_length=80, blank=True)
    packaging_type = models.CharField(max_length=24)
    output = models.CharField(max_length=12, default="both")
    theme = models.CharField(max_length=16, blank=True)
    status = models.CharField(max_length=16, default="draft")
    updated = models.DateTimeField(default=timezone.now)
    variation = models.PositiveIntegerField(default=0)
    saved = models.BooleanField(default=False)

    class Meta:
        ordering = ["-updated", "-pk"]


class Design(models.Model):
    project = models.ForeignKey(
        Project, related_name="designs", on_delete=models.CASCADE
    )
    kind = models.CharField(max_length=12)
    title = models.CharField(max_length=80)
    image = models.ImageField(upload_to="generated/")

    class Meta:
        ordering = ["pk"]
