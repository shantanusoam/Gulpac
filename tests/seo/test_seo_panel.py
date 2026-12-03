from django.contrib.auth import get_user_model
from django.test import TestCase

from seo.models import (
    SeoCrawlIssue,
    SeoGlobalSettings,
    SeoPageMeta,
    SeoRedirect,
    SeoTechnicalSettings,
)

PANEL_URLS = [
    "/seo/panel/",
    "/seo/panel/settings/",
    "/seo/panel/technical/",
    "/seo/panel/meta/",
    "/seo/panel/meta/new/",
    "/seo/panel/redirects/",
    "/seo/panel/redirects/new/",
    "/seo/panel/issues/",
    "/seo/panel/meta/bulk-upload/",
    "/seo/panel/redirects/bulk-upload/",
]


class PanelAccessTests(TestCase):
    def test_panel_requires_staff(self):
        for url in PANEL_URLS:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn("/admin/login/", response["Location"])

    def test_non_staff_user_is_rejected(self):
        get_user_model().objects.create_user(username="plain", password="pw12345!")
        self.client.login(username="plain", password="pw12345!")
        response = self.client.get("/seo/panel/")
        self.assertEqual(response.status_code, 302)

    def test_staff_can_open_every_panel_page(self):
        get_user_model().objects.create_user(
            username="staff", password="pw12345!", is_staff=True
        )
        self.client.login(username="staff", password="pw12345!")
        for url in PANEL_URLS:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)


class PublicEndpointTests(TestCase):
    def test_robots_txt_appends_sitemap(self):
        response = self.client.get("/robots.txt")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/plain")
        body = response.content.decode()
        self.assertIn("User-agent: *", body)
        self.assertIn("Sitemap:", body)
        self.assertIn("/sitemap.xml", body)

    def test_robots_txt_does_not_duplicate_sitemap_line(self):
        technical = SeoTechnicalSettings.load()
        technical.robots_txt_content = "User-agent: *\nAllow: /\nSitemap: https://glupac.in/sitemap.xml"
        technical.save()
        body = self.client.get("/robots.txt").content.decode()
        self.assertEqual(body.lower().count("sitemap:"), 1)

    def test_sitemap_lists_static_pages(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/xml")
        body = response.content.decode()
        self.assertIn("<urlset", body)
        # No canonical base configured, so the requested host is used as-is.
        for path in ("/", "/about/", "/industries/", "/solutions/", "/contact/"):
            self.assertIn(f"<loc>http://testserver{path}</loc>", body)

    def test_sitemap_respects_exclusions(self):
        technical = SeoTechnicalSettings.load()
        technical.sitemap_excluded_paths = "/contact/"
        technical.save()
        body = self.client.get("/sitemap.xml").content.decode()
        self.assertNotIn("<loc>http://testserver/contact/</loc>", body)

    def test_sitemap_override_is_served_verbatim(self):
        technical = SeoTechnicalSettings.load()
        technical.sitemap_xml_override = '<urlset xmlns="x"><url><loc>custom</loc></url></urlset>'
        technical.save()
        body = self.client.get("/sitemap.xml").content.decode()
        self.assertIn("<loc>custom</loc>", body)
        self.assertNotIn("/about/", body)

    def test_sitemap_uses_canonical_base_when_set(self):
        settings_obj = SeoGlobalSettings.load()
        settings_obj.default_canonical_base = "https://glupac.in"
        settings_obj.save()
        body = self.client.get("/sitemap.xml").content.decode()
        self.assertIn("<loc>https://glupac.in/</loc>", body)


class RedirectMiddlewareTests(TestCase):
    def test_active_301_redirect_is_applied_and_counted(self):
        SeoRedirect.objects.create(source_path="/old/", destination_url="/about/")
        response = self.client.get("/old/")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/about/")
        redirect_obj = SeoRedirect.objects.get(source_path="/old/")
        self.assertEqual(redirect_obj.hit_count, 1)
        self.assertIsNotNone(redirect_obj.last_hit_at)

    def test_302_redirect_type(self):
        SeoRedirect.objects.create(
            source_path="/temp/", destination_url="/contact/", redirect_type="302"
        )
        self.assertEqual(self.client.get("/temp/").status_code, 302)

    def test_inactive_redirect_is_ignored(self):
        SeoRedirect.objects.create(
            source_path="/off/", destination_url="/about/", is_active=False
        )
        self.assertEqual(self.client.get("/off/").status_code, 404)

    def test_404_is_logged_once_then_counted(self):
        self.client.get("/does-not-exist/")
        self.client.get("/does-not-exist/")
        issue = SeoCrawlIssue.objects.get(path="/does-not-exist/")
        self.assertEqual(issue.issue_type, "404")
        self.assertEqual(issue.occurrences, 2)

    def test_404_fallback_redirect(self):
        settings_obj = SeoGlobalSettings.load()
        settings_obj.redirect_404_to = "/"
        settings_obj.save()
        response = self.client.get("/missing-page/")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/")

    def test_admin_paths_are_not_logged(self):
        self.client.get("/admin/nonexistent-thing/")
        self.assertFalse(SeoCrawlIssue.objects.filter(path__startswith="/admin/").exists())


class HeadRenderingTests(TestCase):
    def test_page_meta_overrides_template_title(self):
        SeoPageMeta.objects.create(
            page_path="/about/",
            page_label="About",
            meta_title="Panel Title Wins",
            meta_description="Panel description wins over the page default.",
        )
        html = self.client.get("/about/").content.decode()
        self.assertIn("<title>Panel Title Wins</title>", html)
        self.assertIn('content="Panel description wins over the page default."', html)

    def test_template_title_used_when_no_panel_row(self):
        html = self.client.get("/about/").content.decode()
        self.assertIn("About Us — Gulpac", html)

    def test_canonical_and_og_tags_render(self):
        settings_obj = SeoGlobalSettings.load()
        settings_obj.default_canonical_base = "https://glupac.in"
        settings_obj.organization_name = "Gulpac"
        settings_obj.save()
        html = self.client.get("/about/").content.decode()
        self.assertIn('<link rel="canonical" href="https://glupac.in/about/">', html)
        self.assertIn('property="og:site_name" content="Gulpac"', html)
        self.assertIn('property="og:url" content="https://glupac.in/about/"', html)

    def test_noindex_emits_robots_meta(self):
        SeoPageMeta.objects.create(page_path="/about/", noindex=True, nofollow=True)
        html = self.client.get("/about/").content.decode()
        self.assertIn('<meta name="robots" content="noindex,nofollow">', html)

    def test_no_robots_meta_when_indexable(self):
        html = self.client.get("/about/").content.decode()
        self.assertNotIn('name="robots"', html)

    def test_analytics_only_rendered_when_configured(self):
        html = self.client.get("/about/").content.decode()
        self.assertNotIn("googletagmanager.com/gtag/js", html)

        settings_obj = SeoGlobalSettings.load()
        settings_obj.ga_measurement_id = "G-TEST12345"
        settings_obj.save()
        html = self.client.get("/about/").content.decode()
        self.assertIn("googletagmanager.com/gtag/js?id=G-TEST12345", html)

    def test_organization_schema_rendered(self):
        html = self.client.get("/about/").content.decode()
        self.assertIn('<script type="application/ld+json">', html)
        self.assertIn('"@type": "Organization"', html)

    def test_verification_token_rendered(self):
        settings_obj = SeoGlobalSettings.load()
        settings_obj.site_verification_token = "abc-token-123"
        settings_obj.save()
        html = self.client.get("/about/").content.decode()
        self.assertIn('name="google-site-verification" content="abc-token-123"', html)
