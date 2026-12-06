from django.contrib import admin
from django.urls import include, path

from analyzer.views import health, page_not_found, server_error

admin.site.site_header = "SkillSync"
admin.site.site_title = "SkillSync"
admin.site.index_title = "Administration"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health, name="health"),
    path("accounts/", include("accounts.urls")),
    path("", include("analyzer.urls")),
]

handler404 = page_not_found
handler500 = server_error
