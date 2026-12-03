from django.core.management.base import BaseCommand

from seo.models import SeoGlobalSettings, SeoPageMeta, SeoTechnicalSettings

GLOBAL_DEFAULTS = {
    "default_meta_title": "Gulpac — Packaging & Gluing Machine Manufacturer",
    "default_meta_description": (
        "Gulpac manufactures automatic packaging and gluing machines for food, pharma, "
        "cosmetics, paper and textile industries across India."
    ),
    "default_meta_keywords": (
        "packaging machine manufacturer, gluing machine, carton sealing machine, "
        "automatic packaging machinery, India"
    ),
    "title_suffix": " — Gulpac",
    "organization_name": "Gulpac",
    "contact_email": "contact@glupac.in",
    "country": "India",
    "theme_color": "#2d388c",
    "default_canonical_base": "https://glupac.in",
    "enable_breadcrumbs": True,
    "enable_organization_schema": True,
}

# Descriptions sit in the 120-155 character band Google renders without truncating.
PAGE_DEFAULTS = [
    {
        "page_path": "/",
        "page_label": "Home",
        "meta_title": "Packaging & Gluing Machine Manufacturer | Gulpac",
        "meta_description": (
            "Gulpac builds automatic packaging and gluing machines engineered for speed, "
            "precision and reliability. Explore our machinery range."
        ),
        "h1": "Packaging Machines Built For Your Product",
        "sitemap_priority": "1.0",
        "sitemap_changefreq": "weekly",
    },
    {
        "page_path": "/about/",
        "page_label": "About",
        "meta_title": "About Gulpac | Packaging Machinery Engineers",
        "meta_description": (
            "Learn how Gulpac engineers gluing and packaging automation for safer, cleaner "
            "and more efficient production lines across India."
        ),
        "h1": "About Us",
        "sitemap_priority": "0.7",
        "sitemap_changefreq": "yearly",
    },
    {
        "page_path": "/industries/",
        "page_label": "Industries",
        "meta_title": "Industries We Serve | Gulpac Packaging Machines",
        "meta_description": (
            "Gulpac machines serve food, pharma, cosmetics, paper, textile, mattress, wire "
            "and automobile industries with tailored packaging automation."
        ),
        "h1": "Industries We Serve",
        "sitemap_priority": "0.8",
        "sitemap_changefreq": "monthly",
    },
    {
        "page_path": "/solutions/",
        "page_label": "Solutions",
        "meta_title": "Packaging & Gluing Machinery Solutions | Gulpac",
        "meta_description": (
            "Browse the full Gulpac range of gluing, sealing and packaging machines, with "
            "specifications and brochures for every model."
        ),
        "h1": "Our Packaging & Gluing Machinery Solutions",
        "sitemap_priority": "0.9",
        "sitemap_changefreq": "weekly",
    },
    {
        "page_path": "/contact/",
        "page_label": "Contact",
        "meta_title": "Contact Gulpac | Request a Packaging Machine Quote",
        "meta_description": (
            "Talk to Gulpac about your packaging line. Request a quote or a machine "
            "demonstration and our team will respond within one working day."
        ),
        "h1": "Contact Us",
        "sitemap_priority": "0.6",
        "sitemap_changefreq": "yearly",
    },
]


class Command(BaseCommand):
    help = "Seed SEO global settings and starting metadata for the site's fixed pages"

    def add_arguments(self, parser):
        parser.add_argument(
            "--overwrite",
            action="store_true",
            help="Replace metadata on pages that already have a row",
        )

    def handle(self, *args, **options):
        overwrite = options["overwrite"]

        settings_obj = SeoGlobalSettings.load()
        updated_fields = []
        for field, value in GLOBAL_DEFAULTS.items():
            current = getattr(settings_obj, field)
            # Reason: never clobber a value an editor has already set in the panel.
            if overwrite or current in ("", None):
                setattr(settings_obj, field, value)
                updated_fields.append(field)
        settings_obj.save()
        self.stdout.write(f"Global settings: set {len(updated_fields)} field(s).")

        SeoTechnicalSettings.load()
        self.stdout.write("Technical settings row ready.")

        created = 0
        skipped = 0
        for data in PAGE_DEFAULTS:
            page_meta, was_created = SeoPageMeta.objects.get_or_create(
                page_path=data["page_path"],
                defaults=data,
            )
            if was_created:
                created += 1
                continue
            if not overwrite:
                skipped += 1
                continue
            for field, value in data.items():
                setattr(page_meta, field, value)
            page_meta.save()

        self.stdout.write(
            self.style.SUCCESS(f"Seeded {created} page(s); {skipped} already existed.")
        )
        if skipped and not overwrite:
            self.stdout.write("Re-run with --overwrite to replace existing rows.")
