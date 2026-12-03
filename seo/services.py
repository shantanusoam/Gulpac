from django.urls import reverse
from django.utils import timezone

from .models import SeoCrawlIssue, SeoPageMeta, SeoRedirect, SeoTechnicalSettings

# The site's fixed pages. Product detail pages are appended from the database.
STATIC_PAGE_PATHS = [
    "/",
    "/about/",
    "/industries/",
    "/solutions/",
    "/blog/",
    "/contact/",
]


def normalize_path(path):
    """Return a path with a leading slash, preserving any trailing slash."""
    if not path:
        return "/"
    if not path.startswith("/"):
        path = f"/{path}"
    return path


def build_sitemap_urls():
    """Ordered, de-duplicated list of paths for the sitemap."""
    # Reason: imported lazily so the seo app stays loadable without the website app.
    from website.models import BlogPost, Machine  # noqa: PLC0415

    technical = SeoTechnicalSettings.load()
    excluded = {
        normalize_path(line.strip())
        for line in technical.sitemap_excluded_paths.splitlines()
        if line.strip()
    }

    paths = list(STATIC_PAGE_PATHS)
    if technical.include_products_in_sitemap:
        paths.extend(
            reverse("solution_detail", kwargs={"slug": slug})
            for slug in Machine.objects.exclude(slug__isnull=True)
            .exclude(slug="")
            .values_list("slug", flat=True)
        )
    if technical.include_blog_posts_in_sitemap:
        paths.extend(
            reverse("blog_detail", kwargs={"slug": slug})
            for slug in BlogPost.objects.published()
            .exclude(slug="")
            .values_list("slug", flat=True)
        )
    # Any extra path an editor added in the panel should be crawlable too.
    paths.extend(SeoPageMeta.objects.exclude(noindex=True).values_list("page_path", flat=True))

    deduped = []
    seen = set()
    for path in paths:
        normalized = normalize_path(path)
        if normalized in seen or normalized in excluded:
            continue
        seen.add(normalized)
        deduped.append(normalized)
    return deduped


def log_issue(issue_type, path, referrer="", user_agent=""):
    """Record a 404/crawl issue, incrementing the counter when already known."""
    issue, created = SeoCrawlIssue.objects.get_or_create(
        issue_type=issue_type,
        path=path[:255],
        defaults={"referrer": referrer[:500], "user_agent": user_agent[:500]},
    )
    if not created:
        issue.occurrences += 1
        issue.referrer = referrer[:500]
        issue.user_agent = user_agent[:500]
        issue.resolved = False
        issue.last_seen_at = timezone.now()
        issue.save(
            update_fields=["occurrences", "referrer", "user_agent", "resolved", "last_seen_at"]
        )
    return issue


def match_redirect(path):
    """Return the active redirect for a path, recording the hit."""
    redirect_obj = SeoRedirect.objects.filter(source_path=path, is_active=True).first()
    if not redirect_obj:
        return None
    redirect_obj.hit_count += 1
    redirect_obj.last_hit_at = timezone.now()
    redirect_obj.save(update_fields=["hit_count", "last_hit_at"])
    return redirect_obj


def audit_pages():
    """Flag common on-page SEO problems for the dashboard.

    Checks the panel rows an editor controls, plus the site pages that have no
    panel row at all, since those fall back to global defaults.
    """
    problems = []
    rows = {row.page_path: row for row in SeoPageMeta.objects.all()}

    for path in build_sitemap_urls():
        row = rows.get(path)
        if row is None:
            problems.append((path, "No SEO row yet — using site-wide defaults."))
            continue
        if not row.meta_title:
            problems.append((path, "Missing meta title."))
        elif row.title_length > 60:
            problems.append((path, f"Meta title is {row.title_length} characters (aim for under 60)."))
        if not row.meta_description:
            problems.append((path, "Missing meta description."))
        elif row.description_length > 155:
            problems.append(
                (path, f"Meta description is {row.description_length} characters (aim for under 155).")
            )
        elif row.description_length < 70:
            problems.append(
                (path, f"Meta description is only {row.description_length} characters (aim for 120-155).")
            )
        if row.noindex:
            problems.append((path, "Marked noindex — it will be dropped from search results."))

    # Duplicate titles and descriptions dilute relevance across pages.
    for field in ("meta_title", "meta_description"):
        seen = {}
        for row in rows.values():
            value = (getattr(row, field) or "").strip().lower()
            if not value:
                continue
            seen.setdefault(value, []).append(row.page_path)
        for value, paths in seen.items():
            if len(paths) > 1:
                label = field.replace("_", " ")
                problems.append((", ".join(sorted(paths)), f"Duplicate {label} across {len(paths)} pages."))

    return problems
