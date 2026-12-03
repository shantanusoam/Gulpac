from datetime import timedelta
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from website.models import BlogAuthor, BlogCategory, BlogPost, BlogTag

BASE_DIR = Path(__file__).resolve().parents[2]


def make_post(title, **overrides):
    """A published post unless the caller says otherwise."""
    fields = {
        "title": title,
        "content": f"<p>Body copy for {title}.</p>",
        "status": BlogPost.Status.PUBLISHED,
        "published_at": timezone.now() - timedelta(days=1),
    }
    fields.update(overrides)
    tags = fields.pop("tags", None)
    post = BlogPost.objects.create(**fields)
    if tags:
        post.tags.set(tags)
    return post


class BlogModelTest(TestCase):
    def test_slug_is_generated_and_kept_unique(self):
        first = make_post("Choosing A Cartoning Machine")
        second = make_post("Choosing A Cartoning Machine")
        self.assertEqual(first.slug, "choosing-a-cartoning-machine")
        self.assertEqual(second.slug, "choosing-a-cartoning-machine-2")

    def test_publishing_fills_published_at(self):
        post = BlogPost.objects.create(title="Draft First", content="<p>Hi</p>")
        self.assertIsNone(post.published_at)
        self.assertFalse(post.is_published)

        post.status = BlogPost.Status.PUBLISHED
        post.save()
        post.refresh_from_db()
        self.assertIsNotNone(post.published_at)
        self.assertTrue(post.is_published)

    def test_excerpt_falls_back_to_content(self):
        post = make_post("Fallback Excerpt", content="<p>Hot melt runs <strong>hot</strong>.</p>")
        self.assertEqual(post.excerpt_text, "Hot melt runs hot.")

        post.excerpt = "Editor supplied summary."
        post.save()
        self.assertEqual(post.excerpt_text, "Editor supplied summary.")

    def test_reading_minutes_is_at_least_one(self):
        short = make_post("Short One", content="<p>Three words only</p>")
        self.assertEqual(short.reading_minutes, 1)

        long_post = make_post("Long One", content="<p>" + ("word " * 1000) + "</p>")
        self.assertEqual(long_post.reading_minutes, 5)

    def test_published_queryset_excludes_drafts_and_future_posts(self):
        live = make_post("Live Post")
        BlogPost.objects.create(title="Draft Post", content="<p>x</p>")
        make_post("Scheduled Post", published_at=timezone.now() + timedelta(days=3))

        self.assertEqual([post.pk for post in BlogPost.objects.published()], [live.pk])

    def test_cover_alt_text_defaults_to_title(self):
        post = make_post("Alt Text Default")
        self.assertEqual(post.cover_alt_text, "Alt Text Default")
        post.cover_image_alt = "A cartoning line"
        self.assertEqual(post.cover_alt_text, "A cartoning line")

    def test_category_and_tag_absolute_urls_filter_the_blog(self):
        category = BlogCategory.objects.create(name="Machine Guides")
        tag = BlogTag.objects.create(name="Hot Melt")
        self.assertEqual(category.get_absolute_url(), "/blog/?category=machine-guides")
        self.assertEqual(tag.get_absolute_url(), "/blog/?tag=hot-melt")

    def test_author_initials(self):
        self.assertEqual(BlogAuthor(name="Suresh Raj").initials, "SR")
        self.assertEqual(BlogAuthor(name="Glupac").initials, "G")
        self.assertEqual(BlogAuthor(name="").initials, "G")


class BlogListViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.guides = BlogCategory.objects.create(name="Machine Guides", order=1)
        self.maintenance = BlogCategory.objects.create(name="Maintenance", order=2)
        self.tag = BlogTag.objects.create(name="Hot Melt")
        self.author = BlogAuthor.objects.create(name="Suresh Raj", role="Chief Engineer")

        self.guide_post = make_post(
            "Choosing A Cartoning Machine",
            category=self.guides,
            author=self.author,
            excerpt="Picking between a cartoner and a cartonator.",
            published_at=timezone.now() - timedelta(days=1),
        )
        self.glue_post = make_post(
            "Five Hot Melt Glue Faults",
            category=self.maintenance,
            author=self.author,
            content="<p>Stringing comes from glue that runs too hot.</p>",
            published_at=timezone.now() - timedelta(days=5),
            tags=[self.tag],
        )
        self.draft = BlogPost.objects.create(title="Unfinished Thoughts", content="<p>wip</p>")

    def test_blog_page_lists_published_posts_only(self):
        response = self.client.get("/blog/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "website/blog.html")
        self.assertContains(response, "Choosing A Cartoning Machine")
        self.assertContains(response, "Five Hot Melt Glue Faults")
        self.assertNotContains(response, "Unfinished Thoughts")

    def test_blog_page_shows_author_and_reading_time(self):
        response = self.client.get("/blog/")
        self.assertContains(response, "Suresh Raj")
        self.assertContains(response, "min read")

    def test_category_filter(self):
        response = self.client.get("/blog/?category=maintenance")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Five Hot Melt Glue Faults")
        self.assertNotContains(response, "Choosing A Cartoning Machine")
        self.assertEqual(response.context["active_category"], self.maintenance)
        self.assertTrue(response.context["is_filtered"])

    def test_tag_filter(self):
        response = self.client.get("/blog/?tag=hot-melt")
        self.assertContains(response, "Five Hot Melt Glue Faults")
        self.assertNotContains(response, "Choosing A Cartoning Machine")
        self.assertEqual(response.context["active_tag"], self.tag)

    def test_search_matches_title_and_body(self):
        response = self.client.get("/blog/?q=stringing")
        self.assertContains(response, "Five Hot Melt Glue Faults")
        self.assertNotContains(response, "Choosing A Cartoning Machine")
        self.assertEqual(response.context["search_query"], "stringing")

        empty = self.client.get("/blog/?q=zzzznothing")
        self.assertEqual(empty.context["total_count"], 0)
        self.assertContains(empty, "No posts match that yet")

    def test_category_pills_only_list_categories_with_published_posts(self):
        BlogCategory.objects.create(name="Empty Topic", order=3)
        response = self.client.get("/blog/")
        names = [category.name for category in response.context["categories"]]
        self.assertIn("Machine Guides", names)
        self.assertIn("Maintenance", names)
        self.assertNotIn("Empty Topic", names)

    def test_featured_post_is_highlighted_and_not_repeated_in_the_grid(self):
        self.guide_post.is_featured = True
        self.guide_post.save()

        response = self.client.get("/blog/")
        self.assertEqual(response.context["featured_post"], self.guide_post)
        self.assertNotIn(self.guide_post, list(response.context["posts"]))
        self.assertContains(response, "blog-featured")

    def test_featured_card_is_hidden_while_filtering(self):
        self.guide_post.is_featured = True
        self.guide_post.save()

        response = self.client.get("/blog/?category=maintenance")
        self.assertIsNone(response.context["featured_post"])

    def test_pagination_splits_posts_and_keeps_filters(self):
        for index in range(12):
            make_post(f"Bulk Post {index}", category=self.guides)

        first_page = self.client.get("/blog/?category=machine-guides")
        self.assertEqual(len(first_page.context["posts"]), 9)
        self.assertTrue(first_page.context["page_obj"].has_next())
        self.assertEqual(first_page.context["pagination_query"], "category=machine-guides")
        self.assertContains(first_page, "category=machine-guides&amp;page=2")

        second_page = self.client.get("/blog/?category=machine-guides&page=2")
        self.assertEqual(len(second_page.context["posts"]), 4)

    def test_blog_page_renders_cta_section(self):
        response = self.client.get("/blog/")
        self.assertContains(response, "HAVE A PACKAGING")
        self.assertContains(response, "Talk To An Engineer")

    def test_empty_blog_points_the_editor_at_the_admin(self):
        BlogPost.objects.all().delete()
        response = self.client.get("/blog/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No posts published yet")
        self.assertContains(response, "seed_blog")


class BlogDetailViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.category = BlogCategory.objects.create(name="Maintenance")
        self.author = BlogAuthor.objects.create(
            name="Suresh Raj",
            role="Chief Engineer",
            bio="Three decades on the factory floor.",
        )
        self.tag = BlogTag.objects.create(name="Hot Melt")
        self.older = make_post("Older Article", published_at=timezone.now() - timedelta(days=9))
        self.post = make_post(
            "Five Hot Melt Glue Faults",
            category=self.category,
            author=self.author,
            excerpt="Stringing, cold seals and blocked nozzles.",
            content="<h2>Stringing</h2><p>Drop the tank temperature.</p>",
            meta_description="How to clear the five most common hot melt faults.",
            published_at=timezone.now() - timedelta(days=5),
            tags=[self.tag],
        )
        self.newer = make_post(
            "Newer Article",
            category=self.category,
            published_at=timezone.now() - timedelta(days=1),
        )

    def test_detail_page_renders_the_article(self):
        response = self.client.get(f"/blog/{self.post.slug}/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "website/blog_detail.html")
        self.assertContains(response, "Five Hot Melt Glue Faults")
        self.assertContains(response, "<h2>Stringing</h2>", html=True)
        self.assertContains(response, "Drop the tank temperature.")
        self.assertContains(response, "Stringing, cold seals and blocked nozzles.")

    def test_detail_page_shows_author_box_tags_and_share_actions(self):
        response = self.client.get(f"/blog/{self.post.slug}/")
        self.assertContains(response, "Three decades on the factory floor.")
        self.assertContains(response, "Chief Engineer")
        self.assertContains(response, "#Hot Melt")
        self.assertContains(response, "Copy link")
        self.assertContains(response, "linkedin.com/sharing")

    def test_detail_page_uses_the_posts_meta_description(self):
        response = self.client.get(f"/blog/{self.post.slug}/")
        self.assertContains(
            response,
            '<meta name="description" content="How to clear the five most common hot melt faults.">',
            html=True,
        )

    def test_detail_page_emits_article_structured_data(self):
        response = self.client.get(f"/blog/{self.post.slug}/")
        self.assertContains(response, '"@type": "BlogPosting"')
        self.assertContains(response, '"headline": "Five Hot Melt Glue Faults"')

    def test_previous_and_next_follow_publish_order(self):
        response = self.client.get(f"/blog/{self.post.slug}/")
        self.assertEqual(response.context["previous_post"], self.older)
        self.assertEqual(response.context["next_post"], self.newer)

    def test_related_posts_prefer_the_same_category(self):
        response = self.client.get(f"/blog/{self.post.slug}/")
        related = list(response.context["related_posts"])
        self.assertIn(self.newer, related)
        self.assertNotIn(self.post, related)

    def test_view_count_increments_without_touching_updated_at(self):
        before = BlogPost.objects.get(pk=self.post.pk).updated_at
        self.client.get(f"/blog/{self.post.slug}/")
        self.client.get(f"/blog/{self.post.slug}/")
        refreshed = BlogPost.objects.get(pk=self.post.pk)
        self.assertEqual(refreshed.view_count, 2)
        self.assertEqual(refreshed.updated_at, before)

    def test_unknown_slug_returns_404(self):
        self.assertEqual(self.client.get("/blog/no-such-post/").status_code, 404)

    def test_draft_is_hidden_from_visitors_but_visible_to_staff(self):
        draft = BlogPost.objects.create(title="Work In Progress", content="<p>wip</p>")

        self.assertEqual(self.client.get(f"/blog/{draft.slug}/").status_code, 404)

        User.objects.create_superuser("editor", "editor@example.com", "pw-Str0ng!42")
        staff_client = Client()
        staff_client.login(username="editor", password="pw-Str0ng!42")
        response = staff_client.get(f"/blog/{draft.slug}/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This post is a draft")

    def test_scheduled_post_shows_its_go_live_date_to_staff(self):
        scheduled = make_post("Future Article", published_at=timezone.now() + timedelta(days=2))
        self.assertEqual(self.client.get(f"/blog/{scheduled.slug}/").status_code, 404)

        User.objects.create_superuser("editor2", "editor2@example.com", "pw-Str0ng!42")
        staff_client = Client()
        staff_client.login(username="editor2", password="pw-Str0ng!42")
        response = staff_client.get(f"/blog/{scheduled.slug}/")
        self.assertContains(response, "Scheduled for")


class BlogNavigationAndSitemapTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.post = make_post("Indexed Article")

    def test_blog_link_is_in_the_header_and_footer(self):
        response = self.client.get("/")
        self.assertContains(response, 'href="/blog/"')

    def test_sitemap_lists_the_blog_index_and_published_posts(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn("/blog/", body)
        self.assertIn(f"/blog/{self.post.slug}/", body)

    def test_sitemap_omits_drafts(self):
        draft = BlogPost.objects.create(title="Hidden From Crawlers", content="<p>x</p>")
        body = self.client.get("/sitemap.xml").content.decode()
        self.assertNotIn(f"/blog/{draft.slug}/", body)


class BlogAdminTest(TestCase):
    def setUp(self):
        self.client = Client()
        User.objects.create_superuser("admin", "admin@example.com", "pw-Str0ng!42")
        self.client.login(username="admin", password="pw-Str0ng!42")
        self.post = BlogPost.objects.create(title="Admin Draft", content="<p>" + ("word " * 400) + "</p>")

    def test_blog_changelist_and_forms_load(self):
        for url in (
            reverse("admin:website_blogpost_changelist"),
            reverse("admin:website_blogpost_add"),
            reverse("admin:website_blogpost_change", args=[self.post.pk]),
            reverse("admin:website_blogcategory_add"),
            reverse("admin:website_blogtag_add"),
            reverse("admin:website_blogauthor_add"),
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_page_section_admin_add_forms_load(self):
        # Reason: the page_key mixin used to crash every one of these forms.
        for name in (
            "admin:website_herosection_add",
            "admin:website_ctasection_add",
            "admin:website_contactsection_add",
            "admin:website_contactmapsection_add",
            "admin:website_missionvisionsection_add",
        ):
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'name="page_key"')

    def test_blog_admin_offers_the_blog_page_key(self):
        response = self.client.get(reverse("admin:website_herosection_add"))
        self.assertContains(response, 'value="blog"')

    def test_changelist_shows_the_reading_time_and_status_badge(self):
        response = self.client.get(reverse("admin:website_blogpost_change", args=[self.post.pk]))
        self.assertContains(response, "2 min read")

        changelist = self.client.get(reverse("admin:website_blogpost_changelist"))
        self.assertContains(changelist, "Draft")

    def test_publish_action_sets_status_and_date(self):
        self.client.post(
            reverse("admin:website_blogpost_changelist"),
            {"action": "publish_posts", "_selected_action": [str(self.post.pk)]},
            follow=True,
        )
        self.post.refresh_from_db()
        self.assertEqual(self.post.status, BlogPost.Status.PUBLISHED)
        self.assertIsNotNone(self.post.published_at)

    def test_unpublish_action_returns_the_post_to_draft(self):
        self.post.status = BlogPost.Status.PUBLISHED
        self.post.save()

        self.client.post(
            reverse("admin:website_blogpost_changelist"),
            {"action": "unpublish_posts", "_selected_action": [str(self.post.pk)]},
            follow=True,
        )
        self.post.refresh_from_db()
        self.assertEqual(self.post.status, BlogPost.Status.DRAFT)

    def test_duplicate_action_creates_an_independent_draft(self):
        tag = BlogTag.objects.create(name="Hot Melt")
        self.post.tags.set([tag])
        self.post.status = BlogPost.Status.PUBLISHED
        self.post.is_featured = True
        self.post.save()

        self.client.post(
            reverse("admin:website_blogpost_changelist"),
            {"action": "duplicate_posts", "_selected_action": [str(self.post.pk)]},
            follow=True,
        )
        copy = BlogPost.objects.get(title="Admin Draft (copy)")
        self.assertNotEqual(copy.pk, self.post.pk)
        self.assertNotEqual(copy.slug, self.post.slug)
        self.assertEqual(copy.status, BlogPost.Status.DRAFT)
        self.assertIsNone(copy.published_at)
        self.assertFalse(copy.is_featured)
        self.assertEqual(copy.view_count, 0)
        self.assertEqual([item.name for item in copy.tags.all()], ["Hot Melt"])

    def test_feature_actions_toggle_the_flag(self):
        self.client.post(
            reverse("admin:website_blogpost_changelist"),
            {"action": "feature_posts", "_selected_action": [str(self.post.pk)]},
            follow=True,
        )
        self.post.refresh_from_db()
        self.assertTrue(self.post.is_featured)

        self.client.post(
            reverse("admin:website_blogpost_changelist"),
            {"action": "unfeature_posts", "_selected_action": [str(self.post.pk)]},
            follow=True,
        )
        self.post.refresh_from_db()
        self.assertFalse(self.post.is_featured)

    def test_cover_image_preview_renders_once_uploaded(self):
        image_bytes = (BASE_DIR / "website" / "static" / "images" / "factory.png").read_bytes()
        self.post.cover_image = SimpleUploadedFile("cover.png", image_bytes, content_type="image/png")
        self.post.save()

        response = self.client.get(reverse("admin:website_blogpost_change", args=[self.post.pk]))
        self.assertContains(response, "blog/covers/")

        changelist = self.client.get(reverse("admin:website_blogpost_changelist"))
        self.assertContains(changelist, "blog/covers/")


class SeedBlogCommandTest(TestCase):
    def test_seed_blog_creates_published_posts(self):
        from django.core.management import call_command

        call_command("seed_blog", verbosity=0)
        self.assertTrue(BlogPost.objects.published().exists())
        self.assertTrue(BlogCategory.objects.exists())
        self.assertTrue(BlogAuthor.objects.exists())
        self.assertEqual(BlogPost.objects.filter(is_featured=True).count(), 1)

        # Running twice must not duplicate the sample content.
        count = BlogPost.objects.count()
        call_command("seed_blog", verbosity=0)
        self.assertEqual(BlogPost.objects.count(), count)
