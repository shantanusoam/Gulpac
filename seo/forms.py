import csv
import io
import json

from django import forms
from django.core.exceptions import ValidationError

from .models import SeoGlobalSettings, SeoPageMeta, SeoRedirect, SeoTechnicalSettings


def _validate_script_markup(value):
    lowered = (value or "").lower()
    if lowered.count("<script") != lowered.count("</script>"):
        raise ValidationError("Unbalanced <script> tags — check the snippet you pasted.")
    return value


class SeoGlobalSettingsForm(forms.ModelForm):
    class Meta:
        model = SeoGlobalSettings
        fields = [
            "default_meta_title",
            "default_meta_description",
            "default_meta_keywords",
            "title_suffix",
            "organization_name",
            "organization_logo",
            "default_og_image",
            "twitter_handle",
            "theme_color",
            "contact_phone",
            "contact_email",
            "street_address",
            "locality",
            "region",
            "postal_code",
            "country",
            "site_verification_token",
            "bing_verification_token",
            "gtm_id",
            "ga_measurement_id",
            "facebook_pixel_id",
            "header_scripts",
            "footer_scripts",
            "enable_breadcrumbs",
            "enable_organization_schema",
            "default_canonical_base",
            "redirect_404_to",
        ]
        widgets = {
            "default_meta_description": forms.Textarea(attrs={"rows": 3}),
            "header_scripts": forms.Textarea(attrs={"rows": 5}),
            "footer_scripts": forms.Textarea(attrs={"rows": 5}),
        }

    def clean_header_scripts(self):
        return _validate_script_markup(self.cleaned_data["header_scripts"])

    def clean_footer_scripts(self):
        return _validate_script_markup(self.cleaned_data["footer_scripts"])

    def clean_twitter_handle(self):
        return self.cleaned_data["twitter_handle"].strip().lstrip("@")

    def clean_default_canonical_base(self):
        return self.cleaned_data["default_canonical_base"].rstrip("/")


class SeoTechnicalSettingsForm(forms.ModelForm):
    class Meta:
        model = SeoTechnicalSettings
        fields = [
            "robots_txt_content",
            "auto_generate_sitemap",
            "sitemap_xml_override",
            "sitemap_excluded_paths",
            "include_products_in_sitemap",
            "include_blog_posts_in_sitemap",
        ]
        widgets = {
            "robots_txt_content": forms.Textarea(attrs={"rows": 8}),
            "sitemap_xml_override": forms.Textarea(attrs={"rows": 6}),
            "sitemap_excluded_paths": forms.Textarea(attrs={"rows": 4}),
        }

    def clean_sitemap_xml_override(self):
        value = self.cleaned_data["sitemap_xml_override"].strip()
        if value and "<urlset" not in value:
            raise ValidationError("A sitemap override must contain a <urlset> element.")
        return value


class SeoPageMetaForm(forms.ModelForm):
    class Meta:
        model = SeoPageMeta
        fields = [
            "page_path",
            "page_label",
            "meta_title",
            "meta_description",
            "meta_keywords",
            "h1",
            "og_title",
            "og_description",
            "og_image",
            "canonical_url",
            "noindex",
            "nofollow",
            "schema_json_ld",
            "sitemap_priority",
            "sitemap_changefreq",
        ]
        widgets = {
            "meta_description": forms.Textarea(attrs={"rows": 3}),
            "og_description": forms.Textarea(attrs={"rows": 3}),
            "schema_json_ld": forms.Textarea(attrs={"rows": 6}),
        }

    def clean_page_path(self):
        path = (self.cleaned_data["page_path"] or "").strip()
        if not path.startswith("/"):
            path = f"/{path}"
        return path

    def clean_schema_json_ld(self):
        value = (self.cleaned_data["schema_json_ld"] or "").strip()
        if not value:
            return value
        try:
            json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValidationError(f"Invalid JSON-LD: {exc}") from exc
        return value

    def clean_sitemap_priority(self):
        value = self.cleaned_data["sitemap_priority"]
        if value is not None and not (0 <= value <= 1):
            raise ValidationError("Priority must be between 0.0 and 1.0.")
        return value


class SeoRedirectForm(forms.ModelForm):
    class Meta:
        model = SeoRedirect
        fields = ["source_path", "destination_url", "redirect_type", "is_active"]

    def clean_source_path(self):
        path = (self.cleaned_data["source_path"] or "").strip()
        if not path.startswith("/"):
            path = f"/{path}"
        return path


class BulkRedirectUploadForm(forms.Form):
    file = forms.FileField(
        help_text="CSV with columns: source_path, destination_url, redirect_type, is_active"
    )

    def save(self):
        payload = self.cleaned_data["file"].read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(payload))
        processed = 0
        for row in reader:
            source_path = (row.get("source_path") or "").strip()
            destination = (row.get("destination_url") or "").strip()
            if not source_path or not destination:
                continue
            if not source_path.startswith("/"):
                source_path = f"/{source_path}"
            SeoRedirect.objects.update_or_create(
                source_path=source_path,
                defaults={
                    "destination_url": destination,
                    "redirect_type": (row.get("redirect_type") or "301").strip() or "301",
                    "is_active": (row.get("is_active") or "true").strip().lower()
                    in {"1", "true", "yes", "y"},
                },
            )
            processed += 1
        return processed


class BulkMetaUploadForm(forms.Form):
    file = forms.FileField(
        help_text="CSV with columns: page_path, page_label, meta_title, meta_description, meta_keywords"
    )

    def save(self):
        payload = self.cleaned_data["file"].read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(payload))
        processed = 0
        for row in reader:
            page_path = (row.get("page_path") or "").strip()
            if not page_path:
                continue
            if not page_path.startswith("/"):
                page_path = f"/{page_path}"
            SeoPageMeta.objects.update_or_create(
                page_path=page_path,
                defaults={
                    "page_label": (row.get("page_label") or page_path).strip(),
                    "meta_title": (row.get("meta_title") or "").strip(),
                    "meta_description": (row.get("meta_description") or "").strip(),
                    "meta_keywords": (row.get("meta_keywords") or "").strip(),
                },
            )
            processed += 1
        return processed
