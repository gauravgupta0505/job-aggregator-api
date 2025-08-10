"""
URL configuration for job_aggregator project.
"""

from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("job-aggregator/", include("job_aggregator.app.urls")),
    path("admin/", admin.site.urls),
]
