from .models import SeoGlobalSettings, SeoPageMeta


def _absolute(request, url):
    if not url:
        return ""
    if url.startswith(("http://", "https://")):
        return url
    return request.build_absolute_uri(url)


def _organization_schema(request, settings_obj):
    """Organization structured data, built only from fields that are filled in."""
    canonical_base = (settings_obj.default_canonical_base or "").rstrip("/")
    data = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": settings_obj.organization_name or "Gulpac",
        "url": f"{canonical_base}/" if canonical_base else _absolute(request, "/"),
    }
    if settings_obj.organization_logo:
        data["logo"] = _absolute(request, settings_obj.organization_logo.url)
    if settings_obj.contact_phone or settings_obj.contact_email:
        contact = {"@type": "ContactPoint", "contactType": "sales"}
        if settings_obj.contact_phone:
            contact["telephone"] = settings_obj.contact_phone
        if settings_obj.contact_email:
            contact["email"] = settings_obj.contact_email
        data["contactPoint"] = [contact]
    address = {
        key: value
        for key, value in (
            ("streetAddress", settings_obj.street_address),
            ("addressLocality", settings_obj.locality),
            ("addressRegion", settings_obj.region),
            ("postalCode", settings_obj.postal_code),
            ("addressCountry", settings_obj.country),
        )
        if value
    }
    if address:
        data["address"] = {"@type": "PostalAddress", **address}
    return data


def seo_context(request):
    """Expose resolved SEO values to every template.

    Precedence for each value is: the panel's row for this exact path, then
    whatever the page template supplies itself, then the global defaults.
    """
    settings_obj = SeoGlobalSettings.load()
    page_meta = SeoPageMeta.objects.filter(page_path=request.path).first()

    canonical_base = (settings_obj.default_canonical_base or "").rstrip("/")
    if page_meta and page_meta.canonical_url:
        canonical_url = page_meta.canonical_url
    elif canonical_base:
        canonical_url = f"{canonical_base}{request.path}"
    else:
        canonical_url = _absolute(request, request.path)

    og_image = ""
    if page_meta and page_meta.og_image:
        og_image = _absolute(request, page_meta.og_image.url)
    elif settings_obj.default_og_image:
        og_image = _absolute(request, settings_obj.default_og_image.url)

    robots = ""
    if page_meta and (page_meta.noindex or page_meta.nofollow):
        index = "noindex" if page_meta.noindex else "index"
        follow = "nofollow" if page_meta.nofollow else "follow"
        robots = f"{index},{follow}"

    # Reason: resolved here rather than with template filters, because chaining
    # lookups on a null page_meta as a filter argument raises VariableDoesNotExist.
    og_title = next(
        (
            value
            for value in (
                page_meta.og_title if page_meta else "",
                page_meta.meta_title if page_meta else "",
                settings_obj.default_meta_title,
                settings_obj.organization_name,
            )
            if value
        ),
        "",
    )
    og_description = next(
        (
            value
            for value in (
                page_meta.og_description if page_meta else "",
                page_meta.meta_description if page_meta else "",
                settings_obj.default_meta_description,
            )
            if value
        ),
        "",
    )
    keywords = next(
        (
            value
            for value in (
                page_meta.meta_keywords if page_meta else "",
                settings_obj.default_meta_keywords,
            )
            if value
        ),
        "",
    )

    return {
        "seo_global_settings": settings_obj,
        "seo_page_meta": page_meta,
        "seo_canonical_url": canonical_url,
        "seo_og_image": og_image,
        "seo_og_title": og_title,
        "seo_og_description": og_description,
        "seo_keywords": keywords,
        "seo_robots": robots,
        "seo_organization_schema": (
            _organization_schema(request, settings_obj)
            if settings_obj.enable_organization_schema
            else None
        ),
    }
