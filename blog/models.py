from django.db import models
from django.urls import reverse


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("blog:category_posts", args=[self.slug])


class Post(models.Model):
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("published", "Published"),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)

    excerpt = models.TextField(
        blank=True,
        help_text="Short description of the blog post."
    )

    content = models.TextField(
        help_text=(
            "Formatted text. You can write **bold**, *italic*, __underline__, "
            "~~strikethrough~~, and bare http(s) links. Blank line = new paragraph."
        )
    )

    cover_image = models.ImageField(
        upload_to="blog/",
        blank=True,
        null=True
    )

    seo_keywords = models.CharField(
        max_length=500,
        blank=True,
        help_text=(
            "Optional focus keywords/phrases (comma separated) you want this post to "
            "rank for. Leave blank to auto-generate from the title."
        ),
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="posts"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft"
    )

    is_featured = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("blog:post_detail", args=[self.slug])

    def meta_keywords(self):
        """Return SEO keywords for this post.

        Prefers the manually set ``seo_keywords`` field (the author's chosen focus
        phrases), otherwise builds a sensible list from the title, category and slug
        so every post ships with relevant, keyword-rich meta tags out of the box.
        """
        if self.seo_keywords.strip():
            return self.seo_keywords.strip()

        stopwords = {
            "the", "and", "for", "with", "from", "into", "your", "you", "are",
            "was", "were", "that", "this", "how", "what", "why", "when", "where",
            "which", "have", "has", "had", "will", "can", "could", "should",
            "about", "after", "all", "but", "not", "just", "our", "their",
        }
        words = [w for w in self.title.replace("-", " ").split()
                 if len(w) > 2 and w.lower() not in stopwords]
        parts = [self.title]
        if self.category:
            parts.append(self.category.name)
        parts.append(self.slug.replace("-", " "))
        parts += words
        seen, ordered = set(), []
        for part in parts:
            key = part.strip().lower()
            if key and key not in seen:
                seen.add(key)
                ordered.append(part.strip())
        return ", ".join(ordered)


class PostImage(models.Model):
    """Additional gallery images belonging to a single post."""
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="images"
    )
    image = models.ImageField(upload_to="blog/images/")
    caption = models.CharField(max_length=255, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"Image for {self.post.title}"


class Like(models.Model):
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="likes"
    )

    visitor_id = models.UUIDField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["post", "visitor_id"],
                name="unique_post_visitor_like"
            )
        ]

    def __str__(self):
        return f"Like on {self.post.title}"