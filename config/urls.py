from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),

    path("", include("website.urls")),

    path("", include("properties.urls")),

    path(
        "inspections/",
        include("inspections.urls")
    ),

    path(
        "account/",
        include("accounts.urls")
    ),

    path(
        "investment/",
        include("investments.urls")
    ),
    
    path(
        "career/",
        include("careers.urls")
    ),
   
]

from django.http import Http404

def blocked_legacy_cv(request, **kwargs):
    raise Http404

urlpatterns += [path("media/career_cvs/<path:name>", blocked_legacy_cv)]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )