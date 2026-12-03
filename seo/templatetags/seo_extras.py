"""Template helpers for rendering structured data safely."""

from __future__ import annotations

import json

from django import template
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.html import _json_script_escapes
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def ld_json(value) -> str:
    """Serialize a dict for <script type="application/ld+json">.

    Django's built-in json_script filter hardcodes type="application/json",
    which search engines do not read as structured data, so this emits the
    escaped JSON body on its own and lets the template own the script tag.
    """
    if not value:
        return ""
    payload = json.dumps(value, cls=DjangoJSONEncoder).translate(_json_script_escapes)
    return mark_safe(payload)
