from django.urls import path, include
from rest_framework.routers import DefaultRouter
from job_aggregator.app.views.auth import (
    LoginView,
    LogoutView,
    RegisterView,
    UserInfoView,
)

from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
)

from job_aggregator.app.views import (
    HealthCheckView,
    JobSearchView,
    JobDetailView,
    SaveJobView,
    SavedJobViewSet,
    ExportJobsView,
    UserProfileView,
    RecentJobsView,
    JobStatsView,
)

app_name = "job_aggregator"

# Create router for ViewSets
router = DefaultRouter()
router.register(r"jobs/saved", SavedJobViewSet, basename="saved-job")

health_endpoint = [
    path("health/", HealthCheckView.as_view(), name="health"),
]
documentation_endpoints = [
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "docs/",
        SpectacularSwaggerView.as_view(url_name="job_aggregator:schema"),
        name="swagger-ui",
    ),
]
authentication_endpoints = [
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/user/", UserInfoView.as_view(), name="user_info"),
]
user_endpoints = [
    path("user/profile/", UserProfileView.as_view(), name="user_profile"),
]
jobs_endpoints = [
    path("jobs/", JobSearchView.as_view(), name="job_search"),
    path("jobs/recent/", RecentJobsView.as_view(), name="recent_jobs"),
    path("jobs/stats/", JobStatsView.as_view(), name="job_stats"),
    path("jobs/<uuid:id>/", JobDetailView.as_view(), name="job_detail"),
    path("jobs/<uuid:job_id>/save/", SaveJobView.as_view(), name="save_job"),
]
saved_jobs_endpoints = [
    path("", include(router.urls)),
]
export_endpoints = [
    path("jobs/export/", ExportJobsView.as_view(), name="export_jobs"),
    path(
        "jobs/export/<uuid:export_id>/", ExportJobsView.as_view(), name="export_status"
    ),
]
urlpatterns = []

urlpatterns += (
    health_endpoint
    + documentation_endpoints
    + authentication_endpoints
    + user_endpoints
    + jobs_endpoints
    + saved_jobs_endpoints
    + export_endpoints
)
