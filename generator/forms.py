from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Project

User = get_user_model()


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Email")

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Email ini sudah digunakan.")

        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]

        if commit:
            user.save()

        return user




class ProductForm(forms.ModelForm):
    packaging_type = forms.ChoiceField(
        label="Bentuk kemasan",
        choices=[
            ("box", "Kotak · mockup lokal"),
            ("box_ai", "Kotak · artwork AI"),
            ("standing_pouch", "Standing pouch"),
            ("bottle", "Botol"),
            ("sachet", "Sachet"),
            ("jar", "Toples"),
            ("can", "Kaleng"),
        ],
    )
    output = forms.ChoiceField(
        label="Hasil yang diinginkan",
        choices=[
            ("both", "Kemasan dan label"),
            ("packaging", "Kemasan"),
            ("label", "Label"),
        ],
    )

    class Meta:
        model = Project
        fields = [
            "product_name",
            "product_type",
            "description",
            "photo",
            "packaging_type",
            "output",
        ]
        labels = {
            "product_name": "Nama produk",
            "product_type": "Jenis produk (opsional)",
            "description": "Deskripsi produk",
            "photo": "Foto produk",
        }
        widgets = {
            "product_name": forms.TextInput(
                attrs={"placeholder": "Contoh: Popcorn Lezat"}
            ),
            "product_type": forms.TextInput(
                attrs={"placeholder": "Camilan, parfum, minuman…"}
            ),
            "description": forms.Textarea(
                attrs={"rows": 3, "placeholder": "Ceritakan karakter produkmu"}
            ),
            "photo": forms.FileInput(
                attrs={"accept": "image/jpeg,image/png,image/webp"}
            ),
        }

    def clean_photo(self):
        photo = self.cleaned_data["photo"]
        if photo.size > 5 * 1024 * 1024 or photo.image.format not in {
            "JPEG",
            "PNG",
            "WEBP",
        }:
            raise forms.ValidationError("Gunakan JPG, PNG, atau WebP maksimal 5 MB.")
        return photo
