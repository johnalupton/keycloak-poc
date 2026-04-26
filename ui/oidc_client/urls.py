from django.urls import path
from oidc_client import views

app_name = "oidc_client"

urlpatterns = [
    path("discovery/", views.discovery_view, name="discovery"),
    path("login/", views.login_view, name="login"),
    path("callback/", views.callback_view, name="callback"),
    path("token-exchange/", views.token_exchange_view, name="token_exchange"),
    path("validate-id-token/", views.validate_id_token_view, name="validate_id_token"),
    path("me/", views.me_view, name="me"),
    path("logout/", views.logout_view, name="logout"),
]
