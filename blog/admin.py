from django.contrib import admin
from .models import Category, Post, PostImage, Like


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "created_at")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


class PostImageInline(admin.TabularInline):
    """Allow uploading multiple images to a single post right in the editor."""
    model = PostImage
    extra = 1


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "status",
        "is_featured",
        "published_at",
    )

    list_filter = (
        "status",
        "is_featured",
        "category",
    )

    search_fields = (
        "title",
        "excerpt",
        "content",
        "seo_keywords",
    )

    fieldsets = (
        (None, {
            "fields": ("title", "slug", "category", "status", "is_featured"),
        }),
        ("Content", {
            "fields": ("cover_image", "excerpt", "content"),
        }),
        ("SEO", {
            "classes": ("collapse",),
            "fields": ("seo_keywords",),
            "description": (
                "Focus keywords/phrases this post should rank for (comma separated). "
                "If left blank, keywords are generated automatically from the title. "
                "Canonical URLs, meta tags and structured data are added automatically."
            ),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at", "published_at"),
        }),
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    prepopulated_fields = {
        "slug": ("title",)
    }

    inlines = [PostImageInline]


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = (
        "post",
        "visitor_id",
        "created_at",
    )

    list_filter = ("created_at",)

    search_fields = (
        "post__title",
        "visitor_id",
    )

    readonly_fields = (
        "created_at",
    )