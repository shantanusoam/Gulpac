import csv

from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify

from .forms import (
    BulkMetaUploadForm,
    BulkRedirectUploadForm,
    SeoGlobalSettingsForm,
    SeoPageMetaForm,
    SeoRedirectForm,
    SeoTechnicalSettingsForm,
)
from .models import (
    SeoCrawlIssue,
    SeoGlobalSettings,
    SeoPageMeta,
    SeoRedirect,
    SeoTechnicalSettings,
)
from .services import audit_pages, build_sitemap_urls


def seo_staff_required(view):
    """Panel is staff-only; anonymous users are sent to the Django admin login."""
    return user_passes_test(
        lambda u: u.is_authenticated and u.is_staff,
        login_url="/admin/login/",
    )(view)


@seo_staff_required
def dashboard(request):
    issues = audit_pages()
    sitemap_paths = build_sitemap_urls()
    covered = set(SeoPageMeta.objects.values_list("page_path", flat=True))
    context = {
        "meta_pages": SeoPageMeta.objects.count(),
        "redirect_count": SeoRedirect.objects.filter(is_active=True).count(),
        "unresolved_issues": SeoCrawlIssue.objects.filter(resolved=False).count(),
        "sitemap_count": len(sitemap_paths),
        "coverage_missing": [path for path in sitemap_paths if path not in covered],
        "audit_issues": issues,
        "noindex_count": SeoPageMeta.objects.filter(noindex=True).count(),
        "global_settings": SeoGlobalSettings.load(),
        "active_tab": "dashboard",
    }
    return render(request, "seo/dashboard.html", context)


@seo_staff_required
def settings_view(request):
    settings_obj = SeoGlobalSettings.load()
    if request.method == "POST":
        form = SeoGlobalSettingsForm(request.POST, request.FILES, instance=settings_obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Global SEO settings saved.")
            return redirect("seo:settings")
        messages.error(request, "Please correct the errors below.")
    else:
        form = SeoGlobalSettingsForm(instance=settings_obj)
    return render(request, "seo/settings.html", {"form": form, "active_tab": "settings"})


@seo_staff_required
def technical_view(request):
    technical_obj = SeoTechnicalSettings.load()
    if request.method == "POST":
        form = SeoTechnicalSettingsForm(request.POST, instance=technical_obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Technical SEO settings saved.")
            return redirect("seo:technical")
        messages.error(request, "Please correct the errors below.")
    else:
        form = SeoTechnicalSettingsForm(instance=technical_obj)
    return render(
        request,
        "seo/technical.html",
        {"form": form, "sitemap_paths": build_sitemap_urls(), "active_tab": "technical"},
    )


@seo_staff_required
def page_meta_list(request):
    query = (request.GET.get("q") or "").strip()
    items = SeoPageMeta.objects.all()
    if query:
        items = items.filter(page_path__icontains=query)
    covered = set(items.values_list("page_path", flat=True))
    return render(
        request,
        "seo/page_meta_list.html",
        {
            "items": items,
            "query": query,
            # Surface real site URLs that have no row yet, so nothing is forgotten.
            "uncovered": [path for path in build_sitemap_urls() if path not in covered],
            "active_tab": "meta",
        },
    )


@seo_staff_required
def page_meta_edit(request, pk=None):
    instance = SeoPageMeta.objects.filter(pk=pk).first() if pk else None
    if request.method == "POST":
        form = SeoPageMetaForm(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            page_meta = form.save(commit=False)
            if not page_meta.page_label:
                page_meta.page_label = slugify(page_meta.page_path) or page_meta.page_path
            page_meta.save()
            messages.success(request, f"SEO metadata saved for {page_meta.page_path}.")
            return redirect("seo:page_meta_list")
        messages.error(request, "Please correct the errors below.")
    else:
        initial = {}
        prefill = (request.GET.get("path") or "").strip()
        if prefill and not instance:
            initial["page_path"] = prefill
        form = SeoPageMetaForm(instance=instance, initial=initial)
    return render(
        request,
        "seo/page_meta_edit.html",
        {"form": form, "instance": instance, "active_tab": "meta"},
    )


@seo_staff_required
def page_meta_delete(request, pk):
    instance = get_object_or_404(SeoPageMeta, pk=pk)
    if request.method == "POST":
        path = instance.page_path
        instance.delete()
        messages.success(request, f"Removed SEO metadata for {path}.")
    return redirect("seo:page_meta_list")


@seo_staff_required
def redirect_list(request):
    return render(
        request,
        "seo/redirect_list.html",
        {"items": SeoRedirect.objects.all(), "active_tab": "redirects"},
    )


@seo_staff_required
def redirect_edit(request, pk=None):
    instance = SeoRedirect.objects.filter(pk=pk).first() if pk else None
    if request.method == "POST":
        form = SeoRedirectForm(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, "Redirect saved.")
            return redirect("seo:redirect_list")
        messages.error(request, "Please correct the errors below.")
    else:
        form = SeoRedirectForm(instance=instance)
    return render(
        request,
        "seo/redirect_edit.html",
        {"form": form, "instance": instance, "active_tab": "redirects"},
    )


@seo_staff_required
def redirect_delete(request, pk):
    instance = get_object_or_404(SeoRedirect, pk=pk)
    if request.method == "POST":
        instance.delete()
        messages.success(request, "Redirect deleted.")
    return redirect("seo:redirect_list")


@seo_staff_required
def issues_view(request):
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "resolve_all":
            updated = SeoCrawlIssue.objects.filter(resolved=False).update(resolved=True)
            messages.success(request, f"Marked {updated} issue(s) as resolved.")
        elif action == "delete":
            get_object_or_404(SeoCrawlIssue, pk=request.POST.get("issue_id")).delete()
            messages.success(request, "Issue deleted.")
        else:
            issue = get_object_or_404(SeoCrawlIssue, pk=request.POST.get("issue_id"))
            issue.resolved = True
            issue.save(update_fields=["resolved"])
            messages.success(request, f"Marked {issue.path} as resolved.")
        return redirect("seo:issues")
    return render(
        request,
        "seo/issues.html",
        {
            "issues": SeoCrawlIssue.objects.all()[:200],
            "unresolved_count": SeoCrawlIssue.objects.filter(resolved=False).count(),
            "active_tab": "issues",
        },
    )


@seo_staff_required
def bulk_meta(request):
    if request.method == "POST":
        form = BulkMetaUploadForm(request.POST, request.FILES)
        if form.is_valid():
            count = form.save()
            messages.success(request, f"Imported {count} page meta row(s).")
            return redirect("seo:page_meta_list")
        messages.error(request, "Please correct the errors below.")
    else:
        form = BulkMetaUploadForm()
    return render(
        request,
        "seo/bulk_upload.html",
        {
            "form": form,
            "title": "Bulk upload page meta",
            "columns": "page_path,page_label,meta_title,meta_description,meta_keywords",
            "back_url": "seo:page_meta_list",
            "active_tab": "meta",
        },
    )


@seo_staff_required
def bulk_redirects(request):
    if request.method == "POST":
        form = BulkRedirectUploadForm(request.POST, request.FILES)
        if form.is_valid():
            count = form.save()
            messages.success(request, f"Imported {count} redirect(s).")
            return redirect("seo:redirect_list")
        messages.error(request, "Please correct the errors below.")
    else:
        form = BulkRedirectUploadForm()
    return render(
        request,
        "seo/bulk_upload.html",
        {
            "form": form,
            "title": "Bulk upload redirects",
            "columns": "source_path,destination_url,redirect_type,is_active",
            "back_url": "seo:redirect_list",
            "active_tab": "redirects",
        },
    )


@seo_staff_required
def export_meta(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="seo_meta.csv"'
    writer = csv.writer(response)
    writer.writerow(
        ["page_path", "page_label", "meta_title", "meta_description", "meta_keywords", "noindex"]
    )
    for row in SeoPageMeta.objects.all():
        writer.writerow(
            [
                row.page_path,
                row.page_label,
                row.meta_title,
                row.meta_description,
                row.meta_keywords,
                str(row.noindex).lower(),
            ]
        )
    return response


@seo_staff_required
def export_redirects(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="seo_redirects.csv"'
    writer = csv.writer(response)
    writer.writerow(["source_path", "destination_url", "redirect_type", "is_active", "hit_count"])
    for row in SeoRedirect.objects.all():
        writer.writerow(
            [
                row.source_path,
                row.destination_url,
                row.redirect_type,
                str(row.is_active).lower(),
                row.hit_count,
            ]
        )
    return response


# --- Public endpoints (no auth) ------------------------------------------------

def sitemap_xml(request):
    technical = SeoTechnicalSettings.load()
    if technical.sitemap_xml_override.strip():
        return HttpResponse(technical.sitemap_xml_override, content_type="application/xml")

    if not technical.auto_generate_sitemap:
        return HttpResponse(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>',
            content_type="application/xml",
        )

    settings_obj = SeoGlobalSettings.load()
    base_url = (settings_obj.default_canonical_base or "").rstrip("/")
    if not base_url:
        base_url = request.build_absolute_uri("/").rstrip("/")

    meta_by_path = {row.page_path: row for row in SeoPageMeta.objects.all()}
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path in build_sitemap_urls():
        row = meta_by_path.get(path)
        entry = ["  <url>", f"    <loc>{base_url}{path}</loc>"]
        if row:
            entry.append(f"    <lastmod>{row.updated_at.date().isoformat()}</lastmod>")
            if row.sitemap_changefreq:
                entry.append(f"    <changefreq>{row.sitemap_changefreq}</changefreq>")
            entry.append(f"    <priority>{row.sitemap_priority}</priority>")
        entry.append("  </url>")
        lines.extend(entry)
    lines.append("</urlset>")
    return HttpResponse("\n".join(lines), content_type="application/xml")


def robots_txt(request):
    technical = SeoTechnicalSettings.load()
    settings_obj = SeoGlobalSettings.load()
    base_url = (settings_obj.default_canonical_base or "").rstrip("/")
    if not base_url:
        base_url = request.build_absolute_uri("/").rstrip("/")

    content = technical.robots_txt_content.strip() or "User-agent: *\nAllow: /"
    if "sitemap:" not in content.lower():
        content = f"{content}\n\nSitemap: {base_url}/sitemap.xml"
    return HttpResponse(f"{content}\n", content_type="text/plain")
