from django.urls import path

from . import views

app_name = "seo"

urlpatterns = [
    # --- Staff panel ---
    path("seo/panel/", views.dashboard, name="dashboard"),
    path("seo/panel/settings/", views.settings_view, name="settings"),
    path("seo/panel/technical/", views.technical_view, name="technical"),
    path("seo/panel/meta/", views.page_meta_list, name="page_meta_list"),
    path("seo/panel/meta/new/", views.page_meta_edit, name="page_meta_new"),
    path("seo/panel/meta/<int:pk>/", views.page_meta_edit, name="page_meta_edit"),
    path("seo/panel/meta/<int:pk>/delete/", views.page_meta_delete, name="page_meta_delete"),
    path("seo/panel/meta/bulk-upload/", views.bulk_meta, name="bulk_meta"),
    path("seo/panel/meta/export/", views.export_meta, name="export_meta"),
    path("seo/panel/redirects/", views.redirect_list, name="redirect_list"),
    path("seo/panel/redirects/new/", views.redirect_edit, name="redirect_new"),
    path("seo/panel/redirects/<int:pk>/", views.redirect_edit, name="redirect_edit"),
    path("seo/panel/redirects/<int:pk>/delete/", views.redirect_delete, name="redirect_delete"),
    path("seo/panel/redirects/bulk-upload/", views.bulk_redirects, name="bulk_redirects"),
    path("seo/panel/redirects/export/", views.export_redirects, name="export_redirects"),
    path("seo/panel/issues/", views.issues_view, name="issues"),
    # --- Public crawler endpoints ---
    path("sitemap.xml", views.sitemap_xml, name="sitemap_xml"),
    path("robots.txt", views.robots_txt, name="robots_txt"),
]
