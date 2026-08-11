import json
import uuid

from django.contrib.auth import authenticate, login, logout
from django.db.models import Count
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .decorators import admin_required
from .forms import AdminLoginForm, PostForm
from .models import Category, Like, Post, PostImage

SITE_NAME = "TrustNpalSuppliers Blog"
SITE_URL = "https://blog.trustnepalsuppliers.com"
DEFAULT_DESCRIPTION = (
    "Read expert B2B sourcing, supplier and business insights from "
    "TrustNpalSuppliers — no signup required."
)
DEFAULT_KEYWORDS = "trustnepalsuppliers, b2b, suppliers, sourcing, nepal, products"


def _current_visitor_id(request):
    """Return a stable UUID identifying this anonymous visitor/session."""
    if "visitor_id" not in request.session:
        request.session["visitor_id"] = str(uuid.uuid4())
    return uuid.UUID(request.session["visitor_id"])


def _seo(request, title, description=DEFAULT_DESCRIPTION, keywords=DEFAULT_KEYWORDS,
         image=None, obj_type="website", jsonld=None):
    """Build a tidy SEO/structured-data context for a page render."""
    canonical = request.build_absolute_uri()
    og_image = None
    if image:
        og_image = request.build_absolute_uri(image)
    return {
        "seo": {
            "title": title,
            "description": description,
            "keywords": keywords,
            "canonical": canonical,
            "og_type": obj_type,
            "og_title": title,
            "og_description": description,
            "og_image": og_image,
            "jsonld": json.dumps(jsonld) if jsonld else None,
        }
    }


def landing(request):
    """Home / landing page for non-logged-in blog readers."""
    published = (
        Post.objects.filter(status="published")
        .annotate(likes_count=Count("likes"))
    )

    # Ranked by engagement, then recency; featured editor picks first.
    featured_posts = (
        published.filter(is_featured=True)
        .order_by("-likes_count", "-published_at", "-created_at")[:3]
    )
    trending_posts = list(
        published.filter(likes_count__gt=0)
        .order_by("-likes_count", "-published_at", "-created_at")[:3]
    )
    latest_posts = published.order_by("-published_at", "-created_at")[:6]
    trending_max_likes = max((p.likes_count for p in trending_posts), default=0)

    categories = Category.objects.all()

    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE_NAME,
        "url": request.build_absolute_uri(),
        "potentialAction": {
            "@type": "SearchAction",
            "target": request.build_absolute_uri("/") + "?q={search_term_string}",
            "query-input": "required name=search_term_string",
        },
    }

    context = {
        "featured_posts": featured_posts,
        "trending_posts": trending_posts,
        "trending_max_likes": trending_max_likes,
        "latest_posts": latest_posts,
        "categories": categories,
    }
    context.update(_seo(request, "Home — " + SITE_NAME, jsonld=jsonld))
    return render(request, "blog/landing.html", context)


def category_posts(request, slug):
    """Show published posts belonging to a single category."""
    category = get_object_or_404(Category, slug=slug)
    posts = (
        category.posts.filter(status="published")
        .annotate(likes_count=Count("likes"))
        .order_by("-likes_count", "-published_at", "-created_at")
    )

    context = {
        "category": category,
        "posts": posts,
        "categories": Category.objects.all(),
    }
    context.update(
        _seo(
            request,
            f"{category.name} — {SITE_NAME}",
            description=f"Explore all {category.name} posts and supplier insights on {SITE_NAME}.",
            keywords=DEFAULT_KEYWORDS + f", {category.name.lower()}",
            obj_type="CollectionPage",
        )
    )
    return render(request, "blog/category_posts.html", context)


def post_detail(request, slug):
    """Full post read view. Visitors can like via :view:`toggle_like`."""
    post = get_object_or_404(
        Post.objects.filter(status="published")
        .annotate(likes_count=Count("likes")),
        slug=slug,
    )
    visitor_id = _current_visitor_id(request)
    liked = Like.objects.filter(post=post, visitor_id=visitor_id).exists()

    base_similar = Post.objects.filter(status="published").exclude(pk=post.pk)
    if post.category:
        base_similar = base_similar.filter(category=post.category)
    similar_posts = (
        base_similar.annotate(likes_count=Count("likes"))
        .order_by("-likes_count", "-published_at")[:3]
    )

    jsonld = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post.title,
        "description": post.excerpt or post.content[:160],
        "mainEntityOfPage": request.build_absolute_uri(),
        "datePublished": post.published_at.isoformat() if post.published_at else None,
        "dateModified": post.updated_at.isoformat(),
        "author": {"@type": "Organization", "name": SITE_NAME},
        "publisher": {
            "@type": "Organization",
            "name": SITE_NAME,
            "url": SITE_URL,
        },
    }
    if post.cover_image:
        jsonld["image"] = request.build_absolute_uri(post.cover_image.url)

    # Breadcrumb trail → eligible for rich results and helps match category-ish queries.
    breadcrumbs = [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": request.build_absolute_uri("/")},
    ]
    if post.category:
        breadcrumbs.append({
            "@type": "ListItem",
            "position": 2,
            "name": post.category.name,
            "item": request.build_absolute_uri(
                reverse("blog:category_posts", args=[post.category.slug])
            ),
        })
    breadcrumbs.append({
        "@type": "ListItem",
        "position": len(breadcrumbs) + 1,
        "name": post.title,
        "item": request.build_absolute_uri(),
    })
    jsonld["breadcrumb"] = {
        "@type": "BreadcrumbList",
        "itemListElement": breadcrumbs,
    }

    context = {
        "post": post,
        "liked": liked,
        "similar_posts": similar_posts,
        "categories": Category.objects.all(),
    }
    context.update(
        _seo(
            request,
            f"{post.title} — {SITE_NAME}",
            description=(post.excerpt or post.content)[:160],
            keywords=post.meta_keywords(),
            image=post.cover_image.url if post.cover_image else None,
            obj_type="article",
            jsonld=jsonld,
        )
    )
    return render(request, "blog/post_detail.html", context)


def toggle_like(request, slug):
    """Write a like for the anonymous visitor (or remove an existing one).

    AJAX requests get a JSON response with the new state so the page doesn't
    reload; plain (non-JS) form submissions fall back to a redirect.
    """
    post = get_object_or_404(Post, slug=slug, status="published")
    visitor_id = _current_visitor_id(request)
    like, created = Like.objects.get_or_create(post=post, visitor_id=visitor_id)
    if not created:
        like.delete()

    liked = Like.objects.filter(post=post, visitor_id=visitor_id).exists()
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({
            "liked": liked,
            "likes_count": post.likes.count(),
        })
    return redirect(reverse("blog:post_detail", args=[post.slug]))


def admin_login(request):
    """Login page. Only admins (superuser/staff) are allowed to sign in."""
    # Already signed in as an admin? Go straight to the admin area.
    if request.user.is_authenticated and (request.user.is_superuser or request.user.is_staff):
        return redirect(reverse("blog:add_post"))

    next_url = request.GET.get("next") or request.POST.get("next") or reverse("blog:add_post")
    form = AdminLoginForm()

    if request.method == "POST":
        form = AdminLoginForm(request.POST)
        if form.is_valid():
            user = authenticate(
                request,
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password"],
            )
            if user is not None and (user.is_superuser or user.is_staff):
                login(request, user)
                return redirect(next_url)
            message = (
                "Invalid credentials."
                if user is None
                else "This account is not authorized. Only admins can sign in."
            )
            form.add_error(None, message)

    return render(request, "blog/login.html", {"form": form, "next": next_url})


def admin_logout(request):
    """Log the admin out and return to the public blog."""
    logout(request)
    return redirect(reverse("blog:landing"))


@admin_required
def add_post(request):
    """Admin-only page to create a new blog post."""
    # Show the latest posts for quick access while adding.
    recent_posts = Post.objects.all().order_by("-created_at")[:5]
    form = PostForm()

    if request.method == "POST":
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            if post.status == "published" and post.published_at is None:
                post.published_at = timezone.now()
            post.save()

            # Save gallery images (multiple files from the same field)
            gallery_files = request.FILES.getlist("gallery_images")
            for order, img_file in enumerate(gallery_files):
                PostImage.objects.create(post=post, image=img_file, order=order)

            return redirect(reverse("blog:post_detail", args=[post.slug]))

    return render(
        request,
        "blog/post_form.html",
        {"form": form, "recent_posts": recent_posts},
    )


def robots_txt(request):
    """Serve a simple robots.txt that points crawlers to the sitemap."""
    lines = [
        "User-agent: *",
        "Allow: /",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")
