from django.urls import path
from keycloak_demo import views

app_name = "keycloak_demo"

urlpatterns = [
    path("", views.home_view, name="home"),
]
