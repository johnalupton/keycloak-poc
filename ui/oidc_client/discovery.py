from typing import Any

import requests
from django.conf import settings

DiscoveryDocument = dict[str, Any]


class OidcDiscoveryError(RuntimeError):
    """Raised when the OIDC discovery document cannot be loaded or validated."""


def load_discovery_document() -> DiscoveryDocument:
    """Load the OIDC discovery document from Keycloak.

    The discovery document answers where the provider's important OIDC
    endpoints are. For this demo, Django loads it from Keycloak using the
    Docker-internal Keycloak URL.

    :raises OidcDiscoveryError: If the discovery document cannot be loaded.
    :returns: Parsed OIDC discovery document.
    :rtype: DiscoveryDocument
    """

    try:
        response = requests.get(
            settings.OIDC_DISCOVERY_URL,
            timeout=5,
        )
    except requests.RequestException as exc:
        raise OidcDiscoveryError(
            f"Could not fetch OIDC discovery document from {settings.OIDC_DISCOVERY_URL}."
        ) from exc

    if response.status_code != 200:
        raise OidcDiscoveryError(f"OIDC discovery returned HTTP {response.status_code}: {response.text}")

    try:
        discovery_document: DiscoveryDocument = response.json()
    except requests.JSONDecodeError as exc:
        raise OidcDiscoveryError("OIDC discovery response was not valid JSON.") from exc

    validate_discovery_document(discovery_document)

    return discovery_document


def validate_discovery_document(discovery_document: DiscoveryDocument) -> None:
    """Validate the minimal discovery fields needed by this demo.

    This is deliberately narrow. We only check the metadata needed for the
    authorisation code flow, token exchange, user info lookup, logout, and JWKS
    signature validation.

    :param discovery_document: Parsed OIDC discovery document.
    :type discovery_document: DiscoveryDocument
    :raises OidcDiscoveryError: If required discovery metadata is missing.
    :returns: None.
    :rtype: None
    """

    required_fields = [
        "issuer",
        "authorization_endpoint",
        "token_endpoint",
        "userinfo_endpoint",
        "jwks_uri",
        "end_session_endpoint",
    ]

    missing_fields = [field for field in required_fields if not discovery_document.get(field)]

    if missing_fields:
        raise OidcDiscoveryError(f"OIDC discovery document is missing required fields: {', '.join(missing_fields)}.")

    issuer = discovery_document["issuer"]

    if issuer != settings.OIDC_EXPECTED_ISSUER:
        raise OidcDiscoveryError(f"Unexpected issuer. Expected {settings.OIDC_EXPECTED_ISSUER}, got {issuer}.")
