from django.http import HttpRequest, HttpResponse
from django.shortcuts import render


def home_view(request: HttpRequest) -> HttpResponse:
    """Render the minimal demo home page.

    The page links to the OIDC login, claims, and logout endpoints.

    :param request: Incoming Django HTTP request.
    :type request: HttpRequest
    :returns: Rendered demo landing page.
    :rtype: HttpResponse
    """

    return render(request, "keycloak_demo/home.html")
