# Gulpac

Django 5.2 + Tailwind CSS project.

## Stack

- Python 3.12+ / Django 5.2
- Tailwind CSS (via Tailwind CLI)
- Alpine.js — lightweight interactivity
- Motion — animations
- Lucide — icons
- WhiteNoise — static file serving
- Gunicorn — WSGI server

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm install
cp .env.example .env   # edit SECRET_KEY, DEBUG=True
npm run build
python manage.py migrate
python manage.py runserver 127.0.0.1:8011
```

**Important:** `CSRF_TRUSTED_ORIGIN_PORTS` and `CSRF_TRUSTED_ORIGINS` in `.env` must match the port you use with `runserver`. If you change the port (e.g. to `8007`), update both values in `.env` or contact/inquiry form POSTs will fail with a CSRF error.

For live CSS reloading, run this in a second terminal:

```bash
npm run dev
```

## Content admin (products)

Products are managed in Django admin (`/admin/` → **Products**), with fields matching the CMS product form:

- Product SKU ID, name, slug
- **TinyMCE** rich-text description, specifications, and features
- Product category (editable list), product type
- Product image upload and optional PDF brochure
- Meta title / meta description for SEO

Seed demo catalog data with:

```bash
python manage.py seed_demo
```

## Content admin (Esteemed Clients logos)

The scrolling client logos on the home page are managed in Django admin
(`/admin/` → **Website** → **Client logos**): name (used as alt text), logo
image, order, and an active toggle. Logos are split evenly across the two
marquee rows by `order`, and each row is duplicated in the template because the
marquee keyframe scrolls to `-50%`.

If no active logos exist, the home page falls back to the twelve logos bundled
in `website/static/images/brands/`. To load those into the admin as editable
rows (already done in production):

```bash
python manage.py seed_client_logos          # skips logos already uploaded
python manage.py seed_client_logos --clear  # wipe and re-seed
```

## SEO panel

A staff-only control panel at **`/seo/panel/`** (same pattern as the A&A Labels
project). Log in at `/admin/` first; non-staff users are redirected there.

| Screen | Path | What it controls |
| --- | --- | --- |
| Dashboard | `/seo/panel/` | Setup status, on-page audit, URLs missing metadata |
| Page meta | `/seo/panel/meta/` | Per-URL title, description, keywords, OG, canonical, noindex, JSON-LD, sitemap priority |
| Global & analytics | `/seo/panel/settings/` | Fallback meta, Organization details, GSC/Bing verification, GA4, GTM, Meta Pixel, header/footer scripts |
| Technical | `/seo/panel/technical/` | `robots.txt` body, sitemap generation and exclusions |
| Redirects | `/seo/panel/redirects/` | 301/302 rules with hit counters, CSV import/export |
| 404s & issues | `/seo/panel/issues/` | Auto-logged 404s with referrer, resolve/bulk-resolve |

Public endpoints, both generated from the panel:

- `/robots.txt` — panel body plus an auto-appended `Sitemap:` line
- `/sitemap.xml` — fixed pages, every product detail page, and `<lastmod>`,
  `<changefreq>`, `<priority>` from each page's row

### How values resolve

For each page, the first non-empty value wins:

1. the panel's `SeoPageMeta` row for that exact path,
2. the page template's own `{% block title %}` / `{% block meta_description %}`,
3. the global defaults in **Global & analytics**.

So existing hardcoded page titles keep working and the panel overrides them only
where a value is actually filled in. Analytics and verification tags render only
when their field is set — an empty GA4 field emits no script at all.

The head itself lives in `website/templates/website/includes/seo_head.html`
(canonical, robots, OG/Twitter, theme colour, verification, Organization
JSON-LD, GTM/GA4/Pixel). `<title>` and the meta description stay in `base.html`
because they fall back to each page's blocks.

### Seeding

`seed_seo` fills in global defaults and starting metadata for the five fixed
pages. It never overwrites a value an editor has already set:

```bash
python manage.py seed_seo              # fill blanks only
python manage.py seed_seo --overwrite  # replace existing rows
```

Redirects and page meta also import in bulk from CSV via the panel.

### Notes

- `SeoRedirectMiddleware` runs last in the chain so it sees the final 404, and
  skips `/admin/`, `/seo/panel/`, `/tinymce/`, `/static/` and `/media/`.
- Redirect hits and 404 occurrences are counted, so dead inbound links are
  visible rather than guessed at.
- The models are also registered in Django admin under **SEO**, but the panel is
  the intended editing surface.

## Code quality

```bash
ruff check .
ruff format .
djlint website/templates --reformat
```

## Deploy

Live at **https://glupac.in/**.

```bash
scripts/deploy.sh
```

The script is idempotent — it packages the working tree, installs dependencies,
builds assets, migrates, collects static files, and rewrites the systemd unit and
both Nginx vhosts from scratch on every run. Re-running it is the normal way to
ship a change.

### Defaults

| Variable | Default | Purpose |
| --- | --- | --- |
| `REMOTE_USER` / `REMOTE_HOST` | `root` / `168.144.92.215` | SSH target |
| `APP_DIR` | `/var/www/gulpac` | Deploy root (must be under `/opt`, `/srv`, or `/var/www`) |
| `SERVICE_NAME` | `gulpac` | systemd unit + Gunicorn socket name |
| `DOMAIN` | `glupac.in` | Public vhost on 80/443. Set `DOMAIN=""` for IP-only |
| `DOMAIN_ALIASES` | `www.glupac.in` | Served by the vhost, **not** in the certificate |
| `CERT_DOMAINS` | `$DOMAIN` | Names included in the Let's Encrypt certificate |
| `ENABLE_SSL` | `true` | Obtain/renew the cert and serve 443 |
| `HSTS_SECONDS` | `31536000` | Written to the production `.env` |
| `PORT` | `8011` | Plain-HTTP fallback vhost reachable by IP |

### Serving layout

Two Nginx vhosts proxy to the same Gunicorn unix socket:

- `/etc/nginx/sites-available/glupac.in` — ports 80/443. TLS, HTTP→HTTPS
  redirect, and an ACME challenge location for renewals.
- `/etc/nginx/sites-available/gulpac` — port 8011, plain HTTP by IP, kept as a
  fallback if DNS has problems.

The host also serves ~17 unrelated sites from the same Nginx, so the script
**reloads** rather than restarts it, and keeps the Gulpac config in its own
files. Neither vhost is `default_server`.

### TLS

Certificate is issued with `certbot certonly --webroot` (webroot
`/var/www/certbot`) and renewed automatically by the system `certbot.timer`.
The 443 block is written by `deploy.sh` itself rather than by Certbot's in-place
edits, so the config survives redeploys.

`www.glupac.in` is a Hostinger CDN `CNAME` that already 301-redirects to the
apex, so it does not resolve to this server and cannot pass an HTTP-01
challenge. To cover it with TLS, repoint `www` to `168.144.92.215` at Hostinger
and then redeploy with:

```bash
CERT_DOMAINS=glupac.in,www.glupac.in scripts/deploy.sh
```

### Security settings

`SECURE_SSL_REDIRECT` is deliberately left `False`: Nginx performs the redirect
for the domain, and enabling it in Django would break the plain-HTTP `:8011`
fallback. Secure cookies turn on automatically whenever `DEBUG=False`, which
means logins and form POSTs only work over HTTPS — use `https://glupac.in/admin/`
rather than the `:8011` vhost. `manage.py check --deploy` therefore reports
`W005`, `W008`, and `W021` by design.

## Pre-commit hooks

```bash
pre-commit install
```
