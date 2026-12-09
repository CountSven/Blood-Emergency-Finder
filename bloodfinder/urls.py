"""Root URL configuration for Blood Emergency Finder."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Blood Emergency Finder Admin"
admin.site.site_title = "Blood Emergency Finder"
admin.site.index_title = "Manage donors, requests and locations"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("accounts/", include("accounts.urls")),
    path("donors/", include("donors.urls")),
    path("requests/", include("bloodrequests.urls")),
]

if settings.DEBUG:
    # Serve uploaded media files during development.
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
