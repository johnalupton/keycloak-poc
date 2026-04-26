from typing import Any

import requests
from django.conf import settings
from oidc_client.discovery import DiscoveryDocument

TokenResponse = dict[str, Any]


class OidcTokenExchangeError(RuntimeError):
    """Raised when the OIDC token exchange fails."""


def get_back_channel_endpoint(endpoint_url: str) -> str:
    """Convert a browser-facing Keycloak endpoint into a Docker-internal endpoint.

    Keycloak advertises browser-facing endpoints such as
    ``http://localhost:28080``. Django runs inside the ``web`` container, so
    back-channel requests must use the Docker service name instead, such as
    ``http://keycloak:28080``.

    :param endpoint_url: Endpoint URL from the OIDC discovery document.
    :type endpoint_url: str
    :returns: Docker-internal endpoint URL where appropriate.
    :rtype: str
    """

    external_base_url = settings.KEYCLOAK_EXTERNAL_BASE_URL
    internal_base_url = settings.KEYCLOAK_INTERNAL_BASE_URL

    if endpoint_url.startswith(external_base_url):
        return f"{internal_base_url}{endpoint_url.removeprefix(external_base_url)}"

    return endpoint_url


def build_token_request_preview(
    discovery_document: DiscoveryDocument,
    code: str,
) -> dict[str, str]:
    """Build a safe display version of the token exchange request.

    The real request includes the client secret. This preview deliberately
    redacts the secret while still showing the important OIDC parameters.

    :param discovery_document: Parsed OIDC discovery document.
    :type discovery_document: DiscoveryDocument
    :param code: Authorisation code received from Keycloak.
    :type code: str
    :returns: Safe token request preview for display.
    :rtype: dict[str, str]
    """

    discovered_token_endpoint = str(discovery_document["token_endpoint"])
    back_channel_token_endpoint = get_back_channel_endpoint(discovered_token_endpoint)

    return {
        "discovered_token_endpoint": discovered_token_endpoint,
        "back_channel_token_endpoint": back_channel_token_endpoint,
        "grant_type": "authorization_code",
        "client_id": settings.OIDC_CLIENT_ID,
        "client_secret": "[redacted]",
        "redirect_uri": settings.OIDC_REDIRECT_URI,
        "code": code,
    }


def exchange_authorisation_code(
    discovery_document: DiscoveryDocument,
    code: str,
) -> TokenResponse:
    """Exchange an authorisation code for tokens at Keycloak's token endpoint.

    This is the OIDC back-channel token request. Django sends the code, client
    credentials, grant type, and redirect URI directly to Keycloak.

    :param discovery_document: Parsed OIDC discovery document.
    :type discovery_document: DiscoveryDocument
    :param code: Authorisation code received from Keycloak.
    :type code: str
    :raises OidcTokenExchangeError: If Keycloak rejects the token exchange.
    :returns: Parsed token response from Keycloak.
    :rtype: TokenResponse
    """

    discovered_token_endpoint = str(discovery_document["token_endpoint"])
    token_endpoint = get_back_channel_endpoint(discovered_token_endpoint)

    form_data = {
        "grant_type": "authorization_code",
        "client_id": settings.OIDC_CLIENT_ID,
        "client_secret": settings.OIDC_CLIENT_SECRET,
        "redirect_uri": settings.OIDC_REDIRECT_URI,
        "code": code,
    }

    try:
        response = requests.post(
            token_endpoint,
            data=form_data,
            timeout=5,
        )
    except requests.RequestException as exc:
        raise OidcTokenExchangeError(f"Could not call Keycloak token endpoint: {token_endpoint}.") from exc

    try:
        token_response: TokenResponse = response.json()
    except ValueError as exc:
        raise OidcTokenExchangeError(f"Token endpoint returned non-JSON response: {response.text}") from exc

    if response.status_code != 200:
        raise OidcTokenExchangeError(f"Token endpoint returned HTTP {response.status_code}: {token_response}")

    return token_response
