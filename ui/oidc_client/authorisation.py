from urllib.parse import urlencode

from django.conf import settings
from oidc_client.discovery import DiscoveryDocument


def build_authorisation_url(
    discovery_document: DiscoveryDocument,
    state: str,
    nonce: str,
) -> str:
    """Build the Keycloak OIDC authorisation URL.

    The authorisation URL is the front-channel URL that the browser follows to
    Keycloak. It starts the OIDC authorisation code flow.

    :param discovery_document: Parsed OIDC discovery document.
    :type discovery_document: DiscoveryDocument
    :param state: CSRF protection value stored in the local Django session.
    :type state: str
    :param nonce: Replay protection value later expected inside the ID token.
    :type nonce: str
    :returns: Fully formed Keycloak authorisation URL.
    :rtype: str
    """

    authorisation_endpoint = discovery_document["authorization_endpoint"]

    query_params = {
        "client_id": settings.OIDC_CLIENT_ID,
        "redirect_uri": settings.OIDC_REDIRECT_URI,
        "response_type": "code",
        "scope": settings.OIDC_SCOPES,
        "state": state,
        "nonce": nonce,
    }

    return f"{authorisation_endpoint}?{urlencode(query_params)}"
