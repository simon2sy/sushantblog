from django import forms

from .models import Post


class AdminLoginForm(forms.Form):
    """Username/password form used for the admin-only login."""

    username = forms.CharField(
        label="Username",
        widget=forms.TextInput(attrs={"autofocus": True, "autocomplete": "username"}),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )


class PostForm(forms.ModelForm):
    """Admin form to create/edit a blog post."""

    class Meta:
        model = Post
        fields = [
            "title",
            "slug",
            "category",
            "cover_image",
            "excerpt",
            "content",
            "status",
            "is_featured",
        ]
        widgets = {
            "excerpt": forms.Textarea(attrs={"rows": 3}),
            "content": forms.Textarea(attrs={"rows": 14}),
        }
        help_texts = {
            "slug": "Auto-filled from the title if left blank.",
            "content": (
                "Formatted text: **bold**, *italic*, __underline__, ~~strikethrough~~, "
                "and bare http(s) links. Blank line = new paragraph."
            ),
        }