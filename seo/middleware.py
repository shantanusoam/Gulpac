from django.http import HttpResponsePermanentRedirect, HttpResponseRedirect

from .models import SeoGlobalSettings
from .services import log_issue, match_redirect, normalize_path

# Never log or redirect these — they are not content pages.
IGNORED_PREFIXES = ("/admin/", "/seo/panel/", "/tinymce/", "/static/", "/media/")


class SeoRedirectMiddleware:
    """Applies editor-managed redirects and logs 404s for the SEO panel."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = normalize_path(request.path)

        if path.startswith(IGNORED_PREFIXES):
            return self.get_response(request)

        redirect_obj = match_redirect(path)
        if redirect_obj:
            destination = redirect_obj.destination_url
            if redirect_obj.redirect_type == "301":
                return HttpResponsePermanentRedirect(destination)
            return HttpResponseRedirect(destination)

        response = self.get_response(request)

        if response.status_code == 404:
            log_issue(
                issue_type="404",
                path=path,
                referrer=request.META.get("HTTP_REFERER", ""),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
            )
            fallback = self._get_404_fallback()
            if fallback and normalize_path(fallback) != path:
                return HttpResponsePermanentRedirect(fallback)

        return response

    @staticmethod
    def _get_404_fallback():
        try:
            value = (
                SeoGlobalSettings.objects.filter(pk=1)
                .values_list("redirect_404_to", flat=True)
                .first()
            )
        except Exception:
            # Reason: a missing table (pre-migrate) must not break every request.
            return None
        return (value or "").strip() or None
