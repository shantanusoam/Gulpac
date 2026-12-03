from django.core.exceptions import ValidationError
from django.db import models


class SingletonModel(models.Model):
    """Base for settings rows that should only ever have one instance."""

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class SeoGlobalSettings(SingletonModel):
    """Site-wide SEO defaults, verification tokens, and analytics snippets."""

    # --- Defaults used whenever a page has no specific override ---
    default_meta_title = models.CharField(
        max_length=70,
        blank=True,
        default="",
        help_text="Fallback <title> when a page has no title of its own. Keep under 60 characters.",
    )
    default_meta_description = models.CharField(
        max_length=160,
        blank=True,
        default="",
        help_text="Fallback meta description. Keep between 120 and 155 characters.",
    )
    default_meta_keywords = models.CharField(max_length=255, blank=True, default="")
    title_suffix = models.CharField(
        max_length=60,
        blank=True,
        default="",
        help_text="Appended to page titles that do not already contain it, e.g. “ — Gulpac”.",
    )

    # --- Identity and social sharing ---
    organization_name = models.CharField(max_length=150, blank=True, default="Gulpac")
    organization_logo = models.ImageField(
        upload_to="seo/",
        blank=True,
        null=True,
        help_text="Used in the Organization structured data. Square works best.",
    )
    default_og_image = models.ImageField(
        upload_to="seo/",
        blank=True,
        null=True,
        help_text="Link preview image for WhatsApp, Facebook, LinkedIn, and X. 1200×630 recommended.",
    )
    twitter_handle = models.CharField(
        max_length=50,
        blank=True,
        default="",
        help_text="Without the @, e.g. gulpac.",
    )
    theme_color = models.CharField(
        max_length=20,
        blank=True,
        default="#2d388c",
        help_text="Browser UI colour on mobile.",
    )
    contact_phone = models.CharField(max_length=50, blank=True, default="")
    contact_email = models.CharField(max_length=120, blank=True, default="")
    street_address = models.CharField(max_length=255, blank=True, default="")
    locality = models.CharField(max_length=120, blank=True, default="")
    region = models.CharField(max_length=120, blank=True, default="")
    postal_code = models.CharField(max_length=20, blank=True, default="")
    country = models.CharField(max_length=80, blank=True, default="India")

    # --- Verification and analytics ---
    site_verification_token = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Google Search Console verification token (content value only).",
    )
    bing_verification_token = models.CharField(max_length=255, blank=True, default="")
    gtm_id = models.CharField(max_length=32, blank=True, default="", help_text="e.g. GTM-XXXXXXX")
    ga_measurement_id = models.CharField(max_length=32, blank=True, default="", help_text="e.g. G-XXXXXXXXXX")
    facebook_pixel_id = models.CharField(max_length=64, blank=True, default="")
    header_scripts = models.TextField(
        blank=True,
        default="",
        help_text="Raw HTML injected before </head>. Only paste code you trust.",
    )
    footer_scripts = models.TextField(
        blank=True,
        default="",
        help_text="Raw HTML injected before </body>. Only paste code you trust.",
    )

    # --- Behaviour toggles ---
    enable_breadcrumbs = models.BooleanField(
        default=True,
        help_text="Emit BreadcrumbList structured data on inner pages.",
    )
    enable_organization_schema = models.BooleanField(
        default=True,
        help_text="Emit Organization structured data on every page.",
    )
    default_canonical_base = models.URLField(
        blank=True,
        default="",
        help_text="Canonical origin, e.g. https://glupac.in. Leave blank to use the requested host.",
    )
    redirect_404_to = models.CharField(
        max_length=500,
        blank=True,
        default="",
        help_text=(
            "If set, every 404 permanently redirects here (e.g. / for the homepage). "
            "Leave blank to show the normal 404 page."
        ),
    )

    class Meta:
        verbose_name = "SEO global settings"
        verbose_name_plural = "SEO global settings"

    def __str__(self):
        return "SEO global settings"


class SeoPageMeta(models.Model):
    """Per-URL SEO overrides, keyed by request path."""

    page_path = models.CharField(
        max_length=255,
        unique=True,
        help_text="Path including the leading and trailing slash, e.g. /about/",
    )
    page_label = models.CharField(
        max_length=120,
        blank=True,
        default="",
        help_text="Friendly name shown in this panel only.",
    )
    meta_title = models.CharField(max_length=70, blank=True, default="")
    meta_description = models.CharField(max_length=160, blank=True, default="")
    meta_keywords = models.CharField(max_length=255, blank=True, default="")
    h1 = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Reference only — recorded here so the intended single H1 per page is documented.",
    )
    og_title = models.CharField(max_length=120, blank=True, default="", help_text="Defaults to the meta title.")
    og_description = models.CharField(
        max_length=200, blank=True, default="", help_text="Defaults to the meta description."
    )
    og_image = models.ImageField(upload_to="seo/", blank=True, null=True, help_text="Overrides the default share image.")
    canonical_url = models.URLField(
        blank=True,
        default="",
        help_text="Absolute URL. Leave blank to self-canonicalise to this path.",
    )
    noindex = models.BooleanField(default=False, help_text="Ask search engines not to index this page.")
    nofollow = models.BooleanField(default=False, help_text="Ask search engines not to follow links on this page.")
    schema_json_ld = models.TextField(
        blank=True,
        default="",
        help_text="Optional JSON-LD for this page. Must be valid JSON.",
    )
    sitemap_priority = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        default=0.5,
        help_text="Sitemap priority between 0.0 and 1.0.",
    )
    sitemap_changefreq = models.CharField(
        max_length=20,
        blank=True,
        default="monthly",
        choices=(
            ("always", "always"),
            ("hourly", "hourly"),
            ("daily", "daily"),
            ("weekly", "weekly"),
            ("monthly", "monthly"),
            ("yearly", "yearly"),
            ("never", "never"),
        ),
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["page_path"]
        verbose_name = "SEO page metadata"
        verbose_name_plural = "SEO page metadata"

    def __str__(self):
        return f"{self.page_label or self.page_path} ({self.page_path})"

    @property
    def title_length(self):
        return len(self.meta_title or "")

    @property
    def description_length(self):
        return len(self.meta_description or "")


class SeoRedirect(models.Model):
    """Editor-managed 301/302 redirects, applied by SeoRedirectMiddleware."""

    REDIRECT_CHOICES = (("301", "301 permanent"), ("302", "302 temporary"))

    source_path = models.CharField(
        max_length=255,
        unique=True,
        help_text="Old path to catch, e.g. /old-machine/",
    )
    destination_url = models.CharField(
        max_length=500,
        help_text="New path or absolute URL, e.g. /solutions/ or https://glupac.in/solutions/",
    )
    redirect_type = models.CharField(max_length=3, choices=REDIRECT_CHOICES, default="301")
    is_active = models.BooleanField(default=True)
    hit_count = models.PositiveIntegerField(default=0, editable=False)
    last_hit_at = models.DateTimeField(null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["source_path"]
        verbose_name = "SEO redirect"
        verbose_name_plural = "SEO redirects"

    def __str__(self):
        return f"{self.source_path} -> {self.destination_url}"

    def clean(self):
        if self.source_path and self.destination_url == self.source_path:
            raise ValidationError("Redirect destination cannot be the same as the source.")


class SeoTechnicalSettings(SingletonModel):
    """robots.txt body and sitemap generation controls."""

    robots_txt_content = models.TextField(
        blank=True,
        default="User-agent: *\nAllow: /\n",
        help_text="Served at /robots.txt. A Sitemap: line is appended automatically if absent.",
    )
    auto_generate_sitemap = models.BooleanField(
        default=True,
        help_text="Build /sitemap.xml from the site's real URLs.",
    )
    sitemap_xml_override = models.TextField(
        blank=True,
        default="",
        help_text="Paste complete XML to serve instead of the generated sitemap. Leave blank to auto-generate.",
    )
    sitemap_excluded_paths = models.TextField(
        blank=True,
        default="",
        help_text="One path per line to leave out of the sitemap, e.g. /contact/",
    )
    include_products_in_sitemap = models.BooleanField(
        default=True,
        help_text="Include every product detail page (/solutions/<slug>/).",
    )
    include_blog_posts_in_sitemap = models.BooleanField(
        default=True,
        help_text="Include every published blog post (/blog/<slug>/).",
    )

    class Meta:
        verbose_name = "SEO technical settings"
        verbose_name_plural = "SEO technical settings"

    def __str__(self):
        return "SEO technical settings"


class SeoCrawlIssue(models.Model):
    """404s and crawl problems observed in production, logged by the middleware."""

    ISSUE_CHOICES = (("404", "404 not found"), ("crawl", "crawl error"))

    issue_type = models.CharField(max_length=20, choices=ISSUE_CHOICES, default="404")
    path = models.CharField(max_length=255)
    referrer = models.CharField(max_length=500, blank=True, default="")
    user_agent = models.CharField(max_length=500, blank=True, default="")
    occurrences = models.PositiveIntegerField(default=1)
    resolved = models.BooleanField(default=False)
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-last_seen_at"]
        unique_together = ("issue_type", "path")
        verbose_name = "SEO crawl issue"
        verbose_name_plural = "SEO crawl issues"

    def __str__(self):
        return f"{self.issue_type}: {self.path}"
