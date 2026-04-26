"""
URL configuration for keycloak project.
"""

from django.urls import path
from keycloak.views import health

urlpatterns = [
    path("health/", health),
]
