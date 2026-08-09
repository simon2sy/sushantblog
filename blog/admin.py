from django.contrib import admin
from .models import Category, Post, Like


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "created_at")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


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
    )

    prepopulated_fields = {
        "slug": ("title",)
    }

    readonly_fields = (
        "created_at",
        "updated_at",
    )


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