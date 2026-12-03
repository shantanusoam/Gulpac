from django import forms
from django.contrib import admin
from django.db.models import Count
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .admin_mixins import PageSectionAdminMixin
from .admin_widgets import RichTextEditorWidget, StringListField
from .models import (
    BlogAuthor,
    BlogCategory,
    BlogPost,
    BlogTag,
    CTASection,
    CardGridItem,
    CardGridSection,
    ClientLogo,
    ContactInquiry,
    ContactMapSection,
    ContactSection,
    HeroSection,
    Industry,
    Machine,
    MissionVisionSection,
    ProductCategory,
    SiteSettings,
    Testimonial,
)


class HeroSectionAdminForm(forms.ModelForm):
    class Meta:
        model = HeroSection
        fields = "__all__"


class IndustryAdminForm(forms.ModelForm):
    bullet_points = StringListField(
        required=False,
        help_text="Enter one bullet point per line.",
    )

    class Meta:
        model = Industry
        fields = "__all__"


class CardGridItemInlineForm(forms.ModelForm):
    bullet_points = StringListField(
        required=False,
        help_text="One bullet per line.",
    )

    class Meta:
        model = CardGridItem
        fields = "__all__"


class MachineAdminForm(forms.ModelForm):
    class Meta:
        model = Machine
        # Reason: Hunny asked for image upload only — hide legacy static path field.
        exclude = ("image_path",)
        widgets = {
            "description": RichTextEditorWidget(),
            "specifications": RichTextEditorWidget(),
            "features": RichTextEditorWidget(),
            "meta_description": forms.Textarea(attrs={"rows": 4}),
        }


class MissionVisionSectionAdminForm(forms.ModelForm):
    class Meta:
        model = MissionVisionSection
        fields = "__all__"
        widgets = {
            "mission_description": RichTextEditorWidget(),
            "vision_description": RichTextEditorWidget(),
        }


@admin.register(HeroSection)
class HeroSectionAdmin(PageSectionAdminMixin, admin.ModelAdmin):
    form = HeroSectionAdminForm
    list_display = ("page_key", "title", "is_active")
    list_filter = ("page_key", "is_active")
    search_fields = ("page_key", "title", "description")
    fieldsets = (
        (None, {"fields": ("title", "description", "background_image", "is_active")}),
        ("Back link", {"fields": ("back_link_label", "back_link_url")}),
    )


@admin.register(MissionVisionSection)
class MissionVisionSectionAdmin(PageSectionAdminMixin, admin.ModelAdmin):
    form = MissionVisionSectionAdminForm
    list_display = ("page_key", "mission_title", "vision_title", "is_active")
    list_filter = ("page_key", "is_active")
    search_fields = ("page_key", "mission_title", "mission_description", "vision_title", "vision_description")
    fieldsets = (
        ("Mission", {"fields": ("mission_title", "mission_description")}),
        ("Vision", {"fields": ("vision_title", "vision_description")}),
        ("Visibility", {"fields": ("is_active",)}),
    )


@admin.register(Industry)
class IndustryAdmin(admin.ModelAdmin):
    form = IndustryAdminForm
    list_display = ("title", "order", "is_active", "show_on_home")
    list_filter = ("is_active", "show_on_home")
    search_fields = ("title",)
    ordering = ("order", "title")
    fieldsets = (
        ("Basic info", {"fields": ("title", "order")}),
        ("Images", {"fields": ("image", "detail_image")}),
        ("Bullet points", {"fields": ("bullet_points",)}),
        ("Visibility", {"fields": ("is_active", "show_on_home")}),
    )


class CardGridItemInline(admin.TabularInline):
    model = CardGridItem
    form = CardGridItemInlineForm
    extra = 0


@admin.register(CardGridSection)
class CardGridSectionAdmin(admin.ModelAdmin):
    list_display = ("page_key", "section_key", "title", "is_active")
    list_filter = ("is_active", "page_key")
    search_fields = ("page_key", "section_key", "title", "description")
    inlines = [CardGridItemInline]


@admin.register(CTASection)
class CTASectionAdmin(PageSectionAdminMixin, admin.ModelAdmin):
    list_display = ("page_key", "section_key", "heading_prefix", "heading_accent", "is_active")
    list_filter = ("page_key", "is_active")
    search_fields = ("page_key", "section_key", "heading_prefix", "heading_accent", "description")
    fieldsets = (
        (None, {"fields": ("section_key", "heading_prefix", "heading_accent", "description")}),
        ("Call to action", {"fields": ("button_label", "button_url", "background_image")}),
        ("Visibility", {"fields": ("is_active",)}),
    )


@admin.register(ContactSection)
class ContactSectionAdmin(PageSectionAdminMixin, admin.ModelAdmin):
    list_display = ("page_key", "form_title")
    list_filter = ("page_key",)
    search_fields = (
        "page_key",
        "intro_prefix",
        "intro_accent",
        "intro_description",
        "form_title",
        "address_line1",
        "address_line2",
        "phone_card_value",
        "email_card_value",
    )
    fieldsets = (
        ("Intro", {"fields": ("intro_prefix", "intro_accent", "intro_description")}),
        ("Form labels", {"fields": (
            "form_title",
            "name_label", "name_placeholder",
            "email_label", "email_placeholder",
            "phone_label", "phone_placeholder",
            "message_label", "message_placeholder",
            "button_label",
        )}),
        ("Contact cards", {"fields": (
            "address_title", "address_line1", "address_line2",
            "phone_card_title", "phone_card_value", "phone_card_href",
            "email_card_title", "email_card_value", "email_card_href",
        )}),
    )


@admin.register(ContactMapSection)
class ContactMapSectionAdmin(PageSectionAdminMixin, admin.ModelAdmin):
    list_display = ("page_key", "title_prefix", "title_accent")
    list_filter = ("page_key",)
    search_fields = ("page_key", "title_prefix", "title_accent", "description", "map_image_url")
    fieldsets = (
        (None, {"fields": ("title_prefix", "title_accent", "description")}),
        ("Map image", {"fields": ("map_image", "map_image_url")}),
    )


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "code")
    ordering = ("order", "name")


@admin.register(Machine)
class MachineAdmin(admin.ModelAdmin):
    form = MachineAdminForm
    list_display = ("model_number", "name", "category", "product_type", "slug", "order")
    list_filter = ("category", "product_type")
    search_fields = (
        "model_number",
        "slug",
        "name",
        "description",
        "meta_title",
        "meta_description",
        "video_url",
    )
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("order", "model_number")
    # Reason: Match the reference product admin field order for content editors.
    fieldsets = (
        (None, {
            "fields": (
                "model_number",
                "name",
                "description",
                "specifications",
                "features",
                "category",
                "slug",
                "meta_description",
                "meta_title",
                "product_type",
                "brochure",
            ),
        }),
        ("Display & media", {
            "fields": ("product_image", "hero_image", "video_url", "order"),
        }),
    )


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "rating", "order")
    search_fields = ("name", "company", "quote")
    ordering = ("order",)


@admin.register(ClientLogo)
class ClientLogoAdmin(admin.ModelAdmin):
    """Logos for the home page “Esteemed Clients” marquee."""

    list_display = ("logo_preview", "name", "order", "is_active")
    list_display_links = ("logo_preview", "name")
    list_editable = ("order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)
    ordering = ("order", "name")
    readonly_fields = ("logo_preview_large",)
    fieldsets = (
        (None, {
            "fields": ("name", "logo", "logo_preview_large"),
            "description": (
                "These logos scroll in the “Esteemed Clients” band on the home page. "
                "They are split evenly across the two rows by the Order field. "
                "If no active logos exist, the site falls back to the twelve bundled "
                "default logos."
            ),
        }),
        ("Display", {"fields": ("order", "is_active")}),
    )

    @admin.display(description="Logo")
    def logo_preview(self, obj):
        if not obj.logo:
            return "—"
        return format_html(
            '<img src="{}" style="height:44px;width:auto;max-width:130px;'
            'object-fit:contain;background:#fff;border:1px solid #e5e7eb;'
            'border-radius:4px;padding:4px" alt="">',
            obj.logo.url,
        )

    @admin.display(description="Preview")
    def logo_preview_large(self, obj):
        if not obj.logo:
            return "Upload a logo and save to see a preview."
        # Mirrors the 200x130 card the logo is rendered in on the home page.
        return format_html(
            '<div style="width:200px;height:130px;background:#fff;border:1px solid #e5e7eb;'
            'border-radius:10px;display:flex;align-items:center;justify-content:center">'
            '<img src="{}" style="width:100%;height:100%;object-fit:contain;padding:12px" alt=""></div>',
            obj.logo.url,
        )


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    """Singleton settings page — always edits the one Site Settings row."""

    fieldsets = (
        ("Social links", {
            "fields": ("instagram_url", "facebook_url", "linkedin_url", "youtube_url"),
            "description": "Leave a field blank to hide that icon in the footer.",
        }),
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        settings_obj = SiteSettings.load()
        return redirect(reverse("admin:website_sitesettings_change", args=[settings_obj.pk]))


def _status_badge(label, background, color):
    """Small coloured pill used in the blog post changelist."""
    return format_html(
        '<span style="padding:2px 9px;border-radius:999px;background:{};color:{};'
        'font-size:12px;font-weight:600">{}</span>',
        background,
        color,
        label,
    )


class BlogPostAdminForm(forms.ModelForm):
    class Meta:
        model = BlogPost
        fields = "__all__"
        widgets = {
            "content": RichTextEditorWidget(),
            "excerpt": forms.Textarea(attrs={"rows": 3}),
            "meta_description": forms.Textarea(attrs={"rows": 3}),
        }


@admin.register(BlogCategory)
class BlogCategoryAdmin(admin.ModelAdmin):
    """Topics for the filter pills on /blog/."""

    list_display = ("name", "slug", "published_post_count", "order", "is_active")
    list_display_links = ("name",)
    list_editable = ("order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("order", "name")
    fieldsets = (
        (None, {
            "fields": ("name", "slug", "description"),
            "description": "Categories only show up as a filter on the blog page once they have a published post.",
        }),
        ("Display", {"fields": ("order", "is_active")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_post_count=Count("posts"))

    @admin.display(description="Posts", ordering="_post_count")
    def published_post_count(self, obj):
        return obj._post_count


@admin.register(BlogTag)
class BlogTagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "tagged_post_count")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("name",)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_post_count=Count("posts"))

    @admin.display(description="Posts", ordering="_post_count")
    def tagged_post_count(self, obj):
        return obj._post_count


@admin.register(BlogAuthor)
class BlogAuthorAdmin(admin.ModelAdmin):
    list_display = ("photo_thumb", "name", "role", "authored_post_count", "is_active")
    list_display_links = ("photo_thumb", "name")
    list_filter = ("is_active",)
    search_fields = ("name", "role", "bio")
    readonly_fields = ("photo_preview",)
    fieldsets = (
        (None, {"fields": ("name", "role", "bio")}),
        ("Photo", {
            "fields": ("photo", "photo_preview"),
            "description": "Square images look best. Without one, the site shows the author's initials.",
        }),
        ("Links & visibility", {"fields": ("linkedin_url", "is_active")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_post_count=Count("posts"))

    @admin.display(description="Posts", ordering="_post_count")
    def authored_post_count(self, obj):
        return obj._post_count

    @admin.display(description="Photo")
    def photo_thumb(self, obj):
        if not obj.photo:
            return format_html(
                '<div style="width:40px;height:40px;border-radius:50%;background:#2d388c;color:#fff;'
                'display:flex;align-items:center;justify-content:center;font-weight:600;font-size:13px">{}</div>',
                obj.initials,
            )
        return format_html(
            '<img src="{}" style="width:40px;height:40px;border-radius:50%;object-fit:cover" alt="">',
            obj.photo.url,
        )

    @admin.display(description="Preview")
    def photo_preview(self, obj):
        if not obj.photo:
            return "Upload a photo and save to see a preview."
        return format_html(
            '<img src="{}" style="width:120px;height:120px;border-radius:50%;object-fit:cover;'
            'border:1px solid #e5e7eb" alt="">',
            obj.photo.url,
        )


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    """Blog posts shown at /blog/ and /blog/<slug>/."""

    form = BlogPostAdminForm
    list_display = (
        "cover_thumb",
        "title",
        "status_badge",
        "category",
        "author",
        "published_at",
        "is_featured",
        "view_count",
    )
    list_display_links = ("cover_thumb", "title")
    list_editable = ("is_featured",)
    list_filter = ("status", "is_featured", "category", "author", "tags", "published_at")
    list_select_related = ("category", "author")
    search_fields = ("title", "slug", "excerpt", "content", "meta_title", "meta_description")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("category", "author")
    filter_horizontal = ("tags",)
    date_hierarchy = "published_at"
    ordering = ("-published_at", "-created_at")
    readonly_fields = ("cover_preview", "reading_time", "view_count", "created_at", "updated_at")
    actions = ("publish_posts", "unpublish_posts", "feature_posts", "unfeature_posts", "duplicate_posts")
    fieldsets = (
        (None, {
            "fields": ("title", "slug", "category", "author", "tags"),
            "description": "The slug becomes the public URL: /blog/&lt;slug&gt;/.",
        }),
        ("Content", {
            "fields": ("excerpt", "content", "reading_time"),
            "description": "Leave the excerpt blank to use the first lines of the content on cards and previews.",
        }),
        ("Cover image", {"fields": ("cover_image", "cover_image_alt", "cover_preview")}),
        ("Publishing", {
            "fields": ("status", "published_at", "is_featured"),
            "description": (
                "Saving with status Published fills the date automatically. "
                "A future date keeps the post hidden until then. Only the newest featured post "
                "appears in the large highlight card."
            ),
        }),
        ("SEO", {
            "fields": ("meta_title", "meta_description"),
            "classes": ("collapse",),
            "description": "Leave blank to fall back to the post title and excerpt.",
        }),
        ("Stats", {"fields": ("view_count", "created_at", "updated_at"), "classes": ("collapse",)}),
    )

    @admin.display(description="Cover")
    def cover_thumb(self, obj):
        if not obj.cover_image:
            return mark_safe(  # noqa: S308 - fixed markup, no user data
                '<div style="width:72px;height:46px;border-radius:6px;background:#eef1f8;'
                'display:flex;align-items:center;justify-content:center;color:#8891b0;font-size:11px">'
                "no image</div>"
            )
        return format_html(
            '<img src="{}" style="width:72px;height:46px;border-radius:6px;object-fit:cover" alt="">',
            obj.cover_image.url,
        )

    @admin.display(description="Preview")
    def cover_preview(self, obj):
        if not obj.cover_image:
            return "Upload a cover image and save to see a preview."
        return format_html(
            '<img src="{}" style="width:420px;max-width:100%;aspect-ratio:16/9;object-fit:cover;'
            'border-radius:10px;border:1px solid #e5e7eb" alt="">',
            obj.cover_image.url,
        )

    @admin.display(description="Status", ordering="status")
    def status_badge(self, obj):
        if obj.status != BlogPost.Status.PUBLISHED:
            return _status_badge("Draft", "#fef3c7", "#92400e")
        if obj.published_at and obj.published_at > timezone.now():
            return _status_badge("Scheduled", "#dbeafe", "#1e40af")
        return _status_badge("Live", "#dcfce7", "#166534")

    @admin.display(description="Reading time")
    def reading_time(self, obj):
        if not obj.pk:
            return "Save the post to calculate."
        return f"{obj.reading_minutes} min read"

    @admin.action(description="Publish selected posts")
    def publish_posts(self, request, queryset):
        now = timezone.now()
        updated = 0
        for post in queryset:
            post.status = BlogPost.Status.PUBLISHED
            if not post.published_at:
                post.published_at = now
            post.save(update_fields=["status", "published_at", "updated_at"])
            updated += 1
        self.message_user(request, f"Published {updated} post(s).")

    @admin.action(description="Move selected posts back to draft")
    def unpublish_posts(self, request, queryset):
        updated = queryset.update(status=BlogPost.Status.DRAFT)
        self.message_user(request, f"Moved {updated} post(s) back to draft.")

    @admin.action(description="Mark selected posts as featured")
    def feature_posts(self, request, queryset):
        updated = queryset.update(is_featured=True)
        self.message_user(request, f"Featured {updated} post(s).")

    @admin.action(description="Remove featured flag from selected posts")
    def unfeature_posts(self, request, queryset):
        updated = queryset.update(is_featured=False)
        self.message_user(request, f"Removed the featured flag from {updated} post(s).")

    @admin.action(description="Duplicate selected posts as drafts")
    def duplicate_posts(self, request, queryset):
        created = 0
        for post in queryset:
            tags = list(post.tags.all())
            post.pk = None
            post.slug = ""
            post.title = f"{post.title} (copy)"[:220]
            post.status = BlogPost.Status.DRAFT
            post.published_at = None
            post.is_featured = False
            post.view_count = 0
            post.save()
            post.tags.set(tags)
            created += 1
        self.message_user(request, f"Created {created} draft copy(s).")


@admin.register(ContactInquiry)
class ContactInquiryAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "company", "machine_interest", "created_at")
    search_fields = ("name", "email", "company", "message")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)
