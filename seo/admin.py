from django.contrib import admin
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html

from .models import (
    SeoCrawlIssue,
    SeoGlobalSettings,
    SeoPageMeta,
    SeoRedirect,
    SeoTechnicalSettings,
)

PANEL_HINT = (
    'Most editors should use the <a href="/seo/panel/">SEO panel</a> instead — '
    "it groups these settings into guided screens."
)


class SingletonAdmin(admin.ModelAdmin):
    """Always edits row 1; no add or delete."""

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        obj = self.model.load()
        return redirect(
            reverse(
                f"admin:{self.model._meta.app_label}_{self.model._meta.model_name}_change",
                args=[obj.pk],
            )
        )


@admin.register(SeoGlobalSettings)
class SeoGlobalSettingsAdmin(SingletonAdmin):
    fieldsets = (
        ("Defaults", {
            "fields": (
                "default_meta_title",
                "default_meta_description",
                "default_meta_keywords",
                "title_suffix",
            ),
            "description": PANEL_HINT,
        }),
        ("Identity & sharing", {
            "fields": (
                "organization_name",
                "organization_logo",
                "default_og_image",
                "twitter_handle",
                "theme_color",
            ),
        }),
        ("Business details (structured data)", {
            "fields": (
                "contact_phone",
                "contact_email",
                "street_address",
                "locality",
                "region",
                "postal_code",
                "country",
            ),
        }),
        ("Verification & analytics", {
            "fields": (
                "site_verification_token",
                "bing_verification_token",
                "gtm_id",
                "ga_measurement_id",
                "facebook_pixel_id",
                "header_scripts",
                "footer_scripts",
            ),
        }),
        ("Behaviour", {
            "fields": (
                "enable_breadcrumbs",
                "enable_organization_schema",
                "default_canonical_base",
                "redirect_404_to",
            ),
        }),
    )


@admin.register(SeoTechnicalSettings)
class SeoTechnicalSettingsAdmin(SingletonAdmin):
    fieldsets = (
        (None, {
            "fields": (
                "robots_txt_content",
                "auto_generate_sitemap",
                "sitemap_xml_override",
                "sitemap_excluded_paths",
                "include_products_in_sitemap",
                "include_blog_posts_in_sitemap",
            ),
            "description": PANEL_HINT,
        }),
    )


@admin.register(SeoPageMeta)
class SeoPageMetaAdmin(admin.ModelAdmin):
    list_display = (
        "page_path",
        "page_label",
        "meta_title",
        "title_length",
        "description_length",
        "noindex",
        "nofollow",
        "updated_at",
    )
    list_filter = ("noindex", "nofollow", "sitemap_changefreq")
    search_fields = ("page_path", "page_label", "meta_title", "meta_description", "meta_keywords")
    readonly_fields = ("updated_at",)
    fieldsets = (
        ("Page", {"fields": ("page_path", "page_label", "h1"), "description": PANEL_HINT}),
        ("Search result", {"fields": ("meta_title", "meta_description", "meta_keywords")}),
        ("Social share", {"fields": ("og_title", "og_description", "og_image")}),
        ("Indexing", {"fields": ("canonical_url", "noindex", "nofollow")}),
        ("Sitemap", {"fields": ("sitemap_priority", "sitemap_changefreq")}),
        ("Structured data", {"fields": ("schema_json_ld",)}),
        ("Meta", {"fields": ("updated_at",)}),
    )

    @admin.display(description="Title len")
    def title_length(self, obj):
        return obj.title_length

    @admin.display(description="Desc len")
    def description_length(self, obj):
        return obj.description_length


@admin.register(SeoRedirect)
class SeoRedirectAdmin(admin.ModelAdmin):
    list_display = (
        "source_path",
        "destination_url",
        "redirect_type",
        "is_active",
        "hit_count",
        "last_hit_at",
    )
    list_filter = ("redirect_type", "is_active")
    search_fields = ("source_path", "destination_url")
    list_editable = ("is_active",)
    readonly_fields = ("hit_count", "last_hit_at", "created_at")


@admin.register(SeoCrawlIssue)
class SeoCrawlIssueAdmin(admin.ModelAdmin):
    list_display = (
        "path",
        "issue_type",
        "occurrences",
        "resolved",
        "referrer_short",
        "last_seen_at",
    )
    list_filter = ("issue_type", "resolved")
    search_fields = ("path", "referrer", "user_agent")
    readonly_fields = ("first_seen_at", "last_seen_at", "occurrences")
    actions = ("mark_resolved",)

    @admin.display(description="Referrer")
    def referrer_short(self, obj):
        if not obj.referrer:
            return "—"
        return format_html("<span title='{}'>{}</span>", obj.referrer, obj.referrer[:50])

    @admin.action(description="Mark selected issues as resolved")
    def mark_resolved(self, request, queryset):
        updated = queryset.update(resolved=True)
        self.message_user(request, f"Marked {updated} issue(s) as resolved.")
