
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from seo.forms import (
    BulkMetaUploadForm,
    BulkRedirectUploadForm,
    SeoGlobalSettingsForm,
    SeoPageMetaForm,
    SeoRedirectForm,
)
from seo.models import SeoPageMeta, SeoRedirect
from seo.services import audit_pages


def _csv_upload(text, name="upload.csv"):
    return SimpleUploadedFile(name, text.encode("utf-8"), content_type="text/csv")


class PageMetaFormTests(TestCase):
    def test_leading_slash_is_added(self):
        form = SeoPageMetaForm(data={
            "page_path": "about/",
            "sitemap_priority": "0.5",
            "sitemap_changefreq": "monthly",
        })
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["page_path"], "/about/")

    def test_invalid_json_ld_is_rejected(self):
        form = SeoPageMetaForm(data={
            "page_path": "/x/",
            "schema_json_ld": "{not valid json",
            "sitemap_priority": "0.5",
            "sitemap_changefreq": "monthly",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("schema_json_ld", form.errors)

    def test_valid_json_ld_is_accepted(self):
        form = SeoPageMetaForm(data={
            "page_path": "/x/",
            "schema_json_ld": '{"@context": "https://schema.org"}',
            "sitemap_priority": "0.5",
            "sitemap_changefreq": "monthly",
        })
        self.assertTrue(form.is_valid(), form.errors)

    def test_priority_out_of_range_is_rejected(self):
        form = SeoPageMetaForm(data={
            "page_path": "/x/",
            "sitemap_priority": "1.5",
            "sitemap_changefreq": "monthly",
        })
        self.assertFalse(form.is_valid())


class RedirectFormTests(TestCase):
    def test_source_path_normalized(self):
        form = SeoRedirectForm(data={
            "source_path": "old-url/",
            "destination_url": "/about/",
            "redirect_type": "301",
            "is_active": True,
        })
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["source_path"], "/old-url/")

    def test_self_redirect_rejected_by_model_clean(self):
        form = SeoRedirectForm(data={
            "source_path": "/loop/",
            "destination_url": "/loop/",
            "redirect_type": "301",
            "is_active": True,
        })
        self.assertFalse(form.is_valid())


class GlobalSettingsFormTests(TestCase):
    def _base_data(self, **overrides):
        data = {
            "theme_color": "#2d388c",
            "country": "India",
            "organization_name": "Gulpac",
        }
        data.update(overrides)
        return data

    def test_unbalanced_script_tag_rejected(self):
        form = SeoGlobalSettingsForm(data=self._base_data(header_scripts="<script>alert(1)"))
        self.assertFalse(form.is_valid())
        self.assertIn("header_scripts", form.errors)

    def test_balanced_script_tag_allowed(self):
        form = SeoGlobalSettingsForm(
            data=self._base_data(header_scripts="<script>console.log(1)</script>")
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_twitter_handle_at_sign_stripped(self):
        form = SeoGlobalSettingsForm(data=self._base_data(twitter_handle="@gulpac"))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["twitter_handle"], "gulpac")

    def test_canonical_base_trailing_slash_stripped(self):
        form = SeoGlobalSettingsForm(
            data=self._base_data(default_canonical_base="https://glupac.in/")
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["default_canonical_base"], "https://glupac.in")


class BulkUploadTests(TestCase):
    def test_redirect_csv_import_and_update(self):
        form = BulkRedirectUploadForm(
            data={},
            files={"file": _csv_upload(
                "source_path,destination_url,redirect_type,is_active\n"
                "/a/,/about/,301,true\n"
                "b/,/contact/,302,no\n"
            )},
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save(), 2)
        self.assertEqual(SeoRedirect.objects.get(source_path="/a/").destination_url, "/about/")
        # Paths missing a leading slash are normalized on import.
        second = SeoRedirect.objects.get(source_path="/b/")
        self.assertEqual(second.redirect_type, "302")
        self.assertFalse(second.is_active)

    def test_redirect_csv_skips_incomplete_rows(self):
        form = BulkRedirectUploadForm(
            data={},
            files={"file": _csv_upload(
                "source_path,destination_url,redirect_type,is_active\n"
                ",/about/,301,true\n"
                "/ok/,/about/,301,true\n"
            )},
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save(), 1)

    def test_meta_csv_import_is_idempotent(self):
        payload = (
            "page_path,page_label,meta_title,meta_description,meta_keywords\n"
            "/about/,About,About Gulpac,A description,kw\n"
        )
        for _ in range(2):
            form = BulkMetaUploadForm(data={}, files={"file": _csv_upload(payload)})
            self.assertTrue(form.is_valid(), form.errors)
            form.save()
        self.assertEqual(SeoPageMeta.objects.filter(page_path="/about/").count(), 1)

    def test_bom_prefixed_csv_is_handled(self):
        payload = "﻿page_path,page_label,meta_title,meta_description,meta_keywords\n/x/,X,T,D,K\n"
        form = BulkMetaUploadForm(data={}, files={"file": _csv_upload(payload)})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save(), 1)


class AuditTests(TestCase):
    def test_missing_rows_are_flagged(self):
        problems = dict(audit_pages())
        self.assertIn("/", problems)
        self.assertIn("No SEO row yet", problems["/"])

    def test_short_description_flagged(self):
        SeoPageMeta.objects.create(
            page_path="/",
            meta_title="Fine title",
            meta_description="Too short.",
        )
        messages = [problem for path, problem in audit_pages() if path == "/"]
        self.assertTrue(any("only" in m for m in messages), messages)

    def test_overlong_title_flagged(self):
        SeoPageMeta.objects.create(page_path="/", meta_title="x" * 65, meta_description="y" * 130)
        messages = [problem for path, problem in audit_pages() if path == "/"]
        self.assertTrue(any("aim for under 60" in m for m in messages), messages)

    def test_duplicate_titles_flagged(self):
        SeoPageMeta.objects.create(page_path="/", meta_title="Same", meta_description="d" * 130)
        SeoPageMeta.objects.create(page_path="/about/", meta_title="Same", meta_description="e" * 130)
        self.assertTrue(any("Duplicate meta title" in problem for _, problem in audit_pages()))

    def test_clean_page_has_no_problems(self):
        SeoPageMeta.objects.create(
            page_path="/",
            meta_title="A good title for the homepage",
            meta_description="A description that comfortably sits inside the recommended range of characters.",
        )
        problems = [problem for path, problem in audit_pages() if path == "/"]
        self.assertEqual(problems, [])
