import re
from html import unescape

from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.text import Truncator, slugify

from .video import resolve_video_embed_url


def _plain_text(value: str) -> str:
    return unescape(strip_tags(value or "")).strip()


def _unique_slug(model, source: str, *, pk=None, fallback: str = "item") -> str:
    """Slugify ``source`` and add a numeric suffix until the slug is free."""
    base = slugify(source)[:200] or fallback
    candidate = base
    counter = 2
    while model.objects.filter(slug=candidate).exclude(pk=pk).exists():
        suffix = f"-{counter}"
        candidate = f"{base[: 200 - len(suffix)]}{suffix}"
        counter += 1
    return candidate


class Category(models.TextChoices):
    """Legacy category codes kept for seed data and URL filters."""

    GLUING = "GLUING", "Gluing Machines"
    CARTONING = "CARTONING", "Cartoning Machines"
    CARTONATOR = "CARTONATOR", "Cartonator Machines"
    SHIPPER = "SHIPPER", "Shipper Carton Machines"


class ProductType(models.TextChoices):
    NOT_CATEGORIZED = "not_categorized", "Not Categorized"
    STANDARD = "standard", "Standard"
    CUSTOM = "custom", "Custom"


class ProductCategory(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Product category"
        verbose_name_plural = "Product categories"

    def __str__(self):
        return self.name


class PageKey(models.TextChoices):
    HOME = "home", "Home"
    ABOUT = "about", "About"
    INDUSTRIES = "industries", "Industries"
    CONTACT = "contact", "Contact"
    BLOG = "blog", "Blog"


class HeroSection(models.Model):
    page_key = models.CharField(max_length=100, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    background_image = models.ImageField(upload_to="hero_sections/", blank=True, null=True)
    back_link_label = models.CharField(max_length=100, default="Back to Home")
    back_link_url = models.CharField(max_length=255, default="/")
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Hero Section"
        verbose_name_plural = "Hero Sections"

    def __str__(self):
        return self.page_key


class MissionVisionSection(models.Model):
    page_key = models.CharField(max_length=100, unique=True, default="about")
    mission_title = models.CharField(max_length=200, default="Our Mission")
    mission_description = models.TextField(
        default=(
            "To empower global industries with state-of-the-art, customized gluing and packaging automation. "
            "We commit to continuous technological enhancement, ensuring zero defect rates, high operator safety, "
            "and exceptional long-term machinery value."
        ),
        help_text="Supports HTML entered through the TinyMCE admin editor.",
    )
    vision_title = models.CharField(max_length=200, default="Our Vision")
    vision_description = models.TextField(
        default=(
            "To be internationally recognized as the benchmark of excellence in structural packaging systems. "
            "We strive to pioneer intelligence and PLC capabilities, helping modern manufacturing lines transition "
            "cleanly onto green, low-waste automated solutions."
        ),
        help_text="Supports HTML entered through the TinyMCE admin editor.",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Mission & Vision Section"
        verbose_name_plural = "Mission & Vision Sections"

    def __str__(self):
        return self.page_key


class CardGridSection(models.Model):
    page_key = models.CharField(max_length=100)
    section_key = models.CharField(max_length=100)
    title = models.CharField(max_length=200, blank=True, default="")
    description = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Card Grid Section"
        verbose_name_plural = "Card Grid Sections"
        constraints = [
            models.UniqueConstraint(fields=["page_key", "section_key"], name="unique_card_grid_section")
        ]

    def __str__(self):
        return f"{self.page_key}:{self.section_key}"


class CardGridItem(models.Model):
    section = models.ForeignKey(CardGridSection, related_name="cards", on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    image = models.ImageField(upload_to="card_grid/")
    bullet_points = models.JSONField(default=list)
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title


class Industry(models.Model):
    title = models.CharField(max_length=200)
    image = models.ImageField(upload_to="industries/")
    detail_image = models.ImageField(
        upload_to="industries/",
        blank=True,
        null=True,
        help_text="Optional overlay image for the home page carousel.",
    )
    bullet_points = models.JSONField(default=list)
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    show_on_home = models.BooleanField(
        default=True,
        help_text="Show this industry in the home page carousel.",
    )

    class Meta:
        ordering = ["order", "title"]
        verbose_name_plural = "Industries"

    def __str__(self):
        return self.title


class CTASection(models.Model):
    page_key = models.CharField(max_length=100)
    section_key = models.CharField(max_length=100)
    heading_prefix = models.CharField(max_length=200)
    heading_accent = models.CharField(max_length=200)
    description = models.TextField()
    background_image = models.ImageField(upload_to="cta_sections/", blank=True, null=True)
    button_label = models.CharField(max_length=100)
    button_url = models.CharField(max_length=255, default="/contact/")
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "CTA Section"
        verbose_name_plural = "CTA Sections"
        constraints = [
            models.UniqueConstraint(fields=["page_key", "section_key"], name="unique_cta_section")
        ]

    def __str__(self):
        return f"{self.page_key}:{self.section_key}"


class ContactSection(models.Model):
    page_key = models.CharField(max_length=100, unique=True)
    intro_prefix = models.CharField(max_length=100, default="GET IN")
    intro_accent = models.CharField(max_length=100, default="TOUCH")
    intro_description = models.CharField(max_length=255, default="We'd love to hear from you")
    form_title = models.CharField(max_length=200, default="Send us a message")
    name_label = models.CharField(max_length=100, default="Name")
    name_placeholder = models.CharField(max_length=100, default="Your name")
    email_label = models.CharField(max_length=100, default="Email")
    email_placeholder = models.CharField(max_length=100, default="your@email.com")
    phone_label = models.CharField(max_length=100, default="Phone")
    phone_placeholder = models.CharField(max_length=100, default="+91 00000 00000")
    message_label = models.CharField(max_length=100, default="Message")
    message_placeholder = models.CharField(max_length=255, default="Tell us about your requirements...")
    button_label = models.CharField(max_length=100, default="Send Message")

    address_title = models.CharField(max_length=100, default="Address")
    address_line1 = models.CharField(max_length=200, default="B5/9, 1st Floor, Paschim Vihar")
    address_line2 = models.CharField(max_length=200, default="New Delhi-110063")
    phone_card_title = models.CharField(max_length=100, default="Phone")
    phone_card_value = models.CharField(max_length=50, default="+91 97173 33206")
    phone_card_href = models.CharField(max_length=100, default="tel:+919717333206")
    email_card_title = models.CharField(max_length=100, default="Email")
    email_card_value = models.CharField(max_length=100, default="contact@glupac.in")
    email_card_href = models.CharField(max_length=100, default="mailto:contact@glupac.in")

    class Meta:
        verbose_name = "Contact Section"
        verbose_name_plural = "Contact Sections"

    def __str__(self):
        return self.page_key


class ContactMapSection(models.Model):
    page_key = models.CharField(max_length=100, unique=True)
    title_prefix = models.CharField(max_length=100, default="Visit Our")
    title_accent = models.CharField(max_length=100, default="Office")
    description = models.CharField(max_length=255, default="Find us on the map")
    map_image = models.ImageField(upload_to="contact_maps/", blank=True, null=True)
    map_image_url = models.URLField(blank=True, default="")

    class Meta:
        verbose_name = "Contact Map Section"
        verbose_name_plural = "Contact Map Sections"

    def __str__(self):
        return self.page_key

class Machine(models.Model):
    # Reason: SKU must be editable in admin; using it as PK made edits look like creates
    # and falsely failed unique slug validation against the same product.
    model_number = models.CharField(
        "Product SKU ID",
        max_length=50,
        unique=True,
    )
    name = models.CharField(max_length=200)
    description = models.TextField(
        blank=True,
        default="",
        help_text="Supports HTML entered through the TinyMCE admin editor.",
    )
    specifications = models.TextField(
        blank=True,
        default="",
        help_text="Supports HTML entered through the TinyMCE admin editor.",
    )
    features = models.TextField(
        blank=True,
        default="",
        help_text="Supports HTML entered through the TinyMCE admin editor.",
    )
    category = models.ForeignKey(
        ProductCategory,
        related_name="products",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    product_image = models.ImageField(
        upload_to="products/",
        blank=True,
        null=True,
        help_text="Primary product image shown on listing and detail pages.",
    )
    hero_image = models.ImageField(
        upload_to="products/heroes/",
        blank=True,
        null=True,
        help_text="Optional wide background image for this product's solution-page hero.",
    )
    image_path = models.CharField(
        max_length=250,
        blank=True,
        default="",
        help_text="Legacy static path fallback, e.g., 'images/machine1.png'. Prefer Product image upload.",
    )
    slug = models.SlugField(unique=True, blank=True, null=True)
    meta_description = models.TextField(blank=True, default="")
    meta_title = models.CharField(max_length=200, blank=True, default="")
    product_type = models.CharField(
        max_length=50,
        choices=ProductType.choices,
        default=ProductType.NOT_CATEGORIZED,
    )
    brochure = models.FileField(
        upload_to="brochure/",
        blank=True,
        null=True,
        help_text="Optional PDF brochure for this product.",
    )
    video_url = models.TextField(
        blank=True,
        default="",
        help_text="YouTube or Vimeo URL for the PDP video section (e.g. https://youtu.be/…).",
    )
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ["order", "model_number"]
        verbose_name = "Product"
        verbose_name_plural = "Products"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(f"{self.model_number}-{self.name}")
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        if self.slug:
            return reverse("solution_detail", kwargs={"slug": self.slug})
        return reverse("solutions")

    @property
    def image_url(self):
        if self.product_image:
            return self.product_image.url
        if self.image_path:
            from django.templatetags.static import static

            return static(self.image_path)
        return ""

    @property
    def hero_image_url(self):
        """Return the dedicated solution-page hero image, falling back to the product image."""
        if self.hero_image:
            return self.hero_image.url
        return self.image_url

    @property
    def video_embed_url(self) -> str:
        return resolve_video_embed_url(self.video_url)

    @property
    def description_plain(self):
        return _plain_text(self.description)

    @property
    def feature_list(self):
        """Extract plain feature lines from rich-text HTML for card previews."""
        html = self.features or ""
        items = re.findall(r"<li[^>]*>(.*?)</li>", html, flags=re.IGNORECASE | re.DOTALL)
        if items:
            return [_plain_text(item) for item in items if _plain_text(item)]
        text = _plain_text(html)
        return [line.strip("•- \t") for line in text.splitlines() if line.strip()]

    @property
    def specification_rows(self):
        """
        Parse admin HTML into (label, value) pairs for the PDP specs table.
        Supports TinyMCE tables and <li><strong>Label</strong> — value</li> lists.
        """
        html = self.specifications or ""
        rows: list[tuple[str, str]] = []

        for match in re.finditer(r"<tr[^>]*>(.*?)</tr>", html, flags=re.IGNORECASE | re.DOTALL):
            cells = re.findall(
                r"<t[dh][^>]*>(.*?)</t[dh]>",
                match.group(1),
                flags=re.IGNORECASE | re.DOTALL,
            )
            cleaned = [_plain_text(cell) for cell in cells]
            cleaned = [cell for cell in cleaned if cell]
            if len(cleaned) >= 2:
                rows.append((cleaned[0], cleaned[1]))

        if rows:
            return rows

        for item in re.findall(r"<li[^>]*>(.*?)</li>", html, flags=re.IGNORECASE | re.DOTALL):
            text = _plain_text(item)
            if not text:
                continue
            for sep in (" — ", " – ", " - ", ": "):
                if sep in text:
                    label, value = text.split(sep, 1)
                    label, value = label.strip(), value.strip()
                    if label and value:
                        rows.append((label, value))
                        break
            else:
                rows.append((text, ""))

        if rows:
            return rows

        for line in _plain_text(html).splitlines():
            text = line.strip("•- \t")
            if not text:
                continue
            for sep in (" — ", " – ", " - ", ": "):
                if sep in text:
                    label, value = text.split(sep, 1)
                    rows.append((label.strip(), value.strip()))
                    break
            else:
                rows.append((text, ""))
        return rows

    def __str__(self):
        return f"{self.model_number} - {self.name}"

class Testimonial(models.Model):
    name = models.CharField(max_length=150)
    company = models.CharField(max_length=150)
    quote = models.TextField()
    rating = models.IntegerField(default=5)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return f"{self.name} ({self.company})"

class ClientLogo(models.Model):
    """A brand logo in the home page "Esteemed Clients" marquee."""

    name = models.CharField(
        max_length=150,
        help_text="Client or brand name. Used as the logo's alt text for screen readers and SEO.",
    )
    logo = models.ImageField(
        upload_to="clients/",
        help_text="Transparent PNG works best. Displayed inside a 200×130 card, scaled to fit.",
    )
    order = models.IntegerField(
        default=0,
        help_text="Lower numbers appear first. Logos are split evenly across the two scrolling rows in this order.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Uncheck to hide this logo without deleting it.",
    )

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Client logo"
        verbose_name_plural = "Client logos"

    def __str__(self):
        return self.name

class SiteSettings(models.Model):
    """Site-wide settings such as social links, shown in the footer on every page."""

    instagram_url = models.URLField(blank=True, default="", help_text="Leave blank to hide this icon.")
    facebook_url = models.URLField(blank=True, default="", help_text="Leave blank to hide this icon.")
    linkedin_url = models.URLField(blank=True, default="", help_text="Leave blank to hide this icon.")
    youtube_url = models.URLField(blank=True, default="", help_text="Leave blank to hide this icon.")

    class Meta:
        verbose_name = "Site Settings"
        verbose_name_plural = "Site Settings"

    def __str__(self):
        return "Site Settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def social_links(self):
        """Ordered (name, url, lucide icon) tuples for configured social icons only."""
        candidates = (
            ("Instagram", self.instagram_url, "instagram"),
            ("Facebook", self.facebook_url, "facebook"),
            ("LinkedIn", self.linkedin_url, "linkedin"),
            ("YouTube", self.youtube_url, "youtube"),
        )
        return [(name, url, icon) for name, url, icon in candidates if url]


class BlogCategory(models.Model):
    """A topic bucket for blog posts, used by the filter pills on /blog/."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(
        max_length=140,
        unique=True,
        blank=True,
        help_text="Leave blank to generate from the name. Used in the ?category= filter.",
    )
    description = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Optional one-liner shown when this category is the active filter.",
    )
    order = models.IntegerField(default=0, help_text="Lower numbers appear first in the filter bar.")
    is_active = models.BooleanField(default=True, help_text="Uncheck to hide the filter pill.")

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Blog category"
        verbose_name_plural = "Blog categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug(BlogCategory, self.name, pk=self.pk, fallback="category")
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return f"{reverse('blog')}?category={self.slug}"

    def __str__(self):
        return self.name


class BlogTag(models.Model):
    """A free-form keyword attached to posts; also drives the ?tag= filter."""

    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=80, unique=True, blank=True, help_text="Leave blank to generate from the name.")

    class Meta:
        ordering = ["name"]
        verbose_name = "Blog tag"
        verbose_name_plural = "Blog tags"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug(BlogTag, self.name, pk=self.pk, fallback="tag")
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return f"{reverse('blog')}?tag={self.slug}"

    def __str__(self):
        return self.name


class BlogAuthor(models.Model):
    """Byline shown on the post card and in the author box on the detail page."""

    name = models.CharField(max_length=150)
    role = models.CharField(
        max_length=150,
        blank=True,
        default="",
        help_text="Job title shown under the name, e.g. “Head of Engineering”.",
    )
    bio = models.TextField(blank=True, default="", help_text="Short paragraph for the author box.")
    photo = models.ImageField(
        upload_to="blog/authors/",
        blank=True,
        null=True,
        help_text="Square image works best. Falls back to the author's initials.",
    )
    linkedin_url = models.URLField(blank=True, default="", help_text="Leave blank to hide the LinkedIn link.")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Blog author"
        verbose_name_plural = "Blog authors"

    def __str__(self):
        return self.name

    @property
    def initials(self):
        parts = [part for part in self.name.split() if part]
        return "".join(part[0].upper() for part in parts[:2]) or "G"


class BlogPostQuerySet(models.QuerySet):
    def published(self):
        """Posts that are marked published and whose publish date has arrived."""
        return self.filter(
            status=BlogPost.Status.PUBLISHED,
            published_at__lte=timezone.now(),
        )

    def with_related(self):
        return self.select_related("category", "author").prefetch_related("tags")


class BlogPost(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    title = models.CharField(max_length=220)
    slug = models.SlugField(
        max_length=240,
        unique=True,
        blank=True,
        help_text="Leave blank to generate from the title. Changing it changes the public URL.",
    )
    category = models.ForeignKey(
        BlogCategory,
        related_name="posts",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    author = models.ForeignKey(
        BlogAuthor,
        related_name="posts",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    tags = models.ManyToManyField(BlogTag, related_name="posts", blank=True)
    excerpt = models.TextField(
        max_length=400,
        blank=True,
        default="",
        help_text="Short summary for the card and link previews. Left blank, it is taken from the content.",
    )
    content = models.TextField(
        blank=True,
        default="",
        help_text="Supports HTML entered through the TinyMCE admin editor.",
    )
    cover_image = models.ImageField(
        upload_to="blog/covers/",
        blank=True,
        null=True,
        help_text="Shown on the card and at the top of the post. 1600×900 works best.",
    )
    cover_image_alt = models.CharField(
        max_length=200,
        blank=True,
        default="",
        help_text="Describes the image for screen readers. Defaults to the post title.",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Set automatically when you publish. A future date keeps the post hidden until then.",
    )
    is_featured = models.BooleanField(
        default=False,
        help_text="Show this post in the large highlight card at the top of the blog page.",
    )
    meta_title = models.CharField(max_length=200, blank=True, default="")
    meta_description = models.TextField(blank=True, default="")
    view_count = models.PositiveIntegerField(default=0, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = BlogPostQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at", "-created_at"]
        verbose_name = "Blog post"
        verbose_name_plural = "Blog posts"
        indexes = [models.Index(fields=["status", "-published_at"], name="blogpost_status_pubdate_idx")]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug(BlogPost, self.title, pk=self.pk, fallback="post")
        # Reason: editors flip Status to Published without touching the date field.
        if self.status == self.Status.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("blog_detail", kwargs={"slug": self.slug})

    def __str__(self):
        return self.title

    @property
    def is_published(self):
        return self.status == self.Status.PUBLISHED and bool(self.published_at) and self.published_at <= timezone.now()

    @property
    def content_plain(self):
        return _plain_text(self.content)

    @property
    def excerpt_text(self):
        """Card/preview summary — the editor's excerpt, else the start of the content."""
        if self.excerpt:
            return self.excerpt
        return Truncator(self.content_plain).chars(190)

    @property
    def reading_minutes(self):
        words = len(self.content_plain.split())
        return max(1, round(words / 200)) if words else 1

    @property
    def cover_image_url(self):
        return self.cover_image.url if self.cover_image else ""

    @property
    def cover_alt_text(self):
        return self.cover_image_alt or self.title


class ContactInquiry(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    company = models.CharField(max_length=150, blank=True, default="")
    message = models.TextField()
    machine_interest = models.CharField(max_length=50, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Contact Inquiries"

    def __str__(self):
        return f"Inquiry from {self.name} - {self.company}"
