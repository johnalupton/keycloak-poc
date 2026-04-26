from django.urls import include, path
from keycloak.views import health

urlpatterns = [
    path("health/", health),
    path("", include("keycloak_demo.urls")),
    path("oidc/", include("oidc_client.urls")),
]
