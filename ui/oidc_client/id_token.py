import json
from typing import Any

import jwt  # type: ignore
import requests
from django.conf import settings
from jwt import PyJWKClientError  # type: ignore
from jwt.algorithms import RSAAlgorithm  # type: ignore
from oidc_client.discovery import DiscoveryDocument
from oidc_client.token_exchange import get_back_channel_endpoint

JsonDict = dict[str, Any]


class OidcIdTokenValidationError(RuntimeError):
    """Raised when ID token validation fails."""


def get_unverified_id_token_header(id_token: str) -> JsonDict:
    """Read the ID token header without trusting the token.

    The header is read before signature validation so Django can identify the
    signing key ID, known as ``kid``.

    :param id_token: Encoded ID token received from Keycloak.
    :type id_token: str
    :raises OidcIdTokenValidationError: If the token header cannot be decoded.
    :returns: Unverified JWT header.
    :rtype: JsonDict
    """

    try:
        header: JsonDict = jwt.get_unverified_header(id_token)
    except jwt.PyJWTError as exc:
        raise OidcIdTokenValidationError("Could not decode ID token header.") from exc

    return header


def load_jwks(discovery_document: DiscoveryDocument) -> JsonDict:
    """Load the JSON Web Key Set from Keycloak.

    JWKS answers which public keys can verify tokens issued by Keycloak. The
    discovery document tells Django where the JWKS endpoint is.

    :param discovery_document: Parsed OIDC discovery document.
    :type discovery_document: DiscoveryDocument
    :raises OidcIdTokenValidationError: If the JWKS document cannot be loaded.
    :returns: Parsed JWKS document.
    :rtype: JsonDict
    """

    discovered_jwks_uri = str(discovery_document["jwks_uri"])
    back_channel_jwks_uri = get_back_channel_endpoint(discovered_jwks_uri)

    try:
        response = requests.get(
            back_channel_jwks_uri,
            timeout=5,
        )
    except requests.RequestException as exc:
        raise OidcIdTokenValidationError(f"Could not fetch JWKS from {back_channel_jwks_uri}.") from exc

    if response.status_code != 200:
        raise OidcIdTokenValidationError(f"JWKS endpoint returned HTTP {response.status_code}: {response.text}")

    try:
        jwks: JsonDict = response.json()
    except ValueError as exc:
        raise OidcIdTokenValidationError("JWKS response was not valid JSON.") from exc

    if not isinstance(jwks.get("keys"), list):
        raise OidcIdTokenValidationError("JWKS document does not contain a keys list.")

    return jwks


def find_matching_jwk(jwks: JsonDict, kid: str) -> JsonDict:
    """Find the JWKS key matching the ID token ``kid``.

    The ID token header identifies which signing key was used. Django must find
    the public key with the same ``kid`` in Keycloak's JWKS document.

    :param jwks: Parsed JWKS document.
    :type jwks: JsonDict
    :param kid: Key ID from the ID token header.
    :type kid: str
    :raises OidcIdTokenValidationError: If no matching key exists.
    :returns: Matching JWK.
    :rtype: JsonDict
    """

    for jwk in jwks["keys"]:
        if jwk.get("kid") == kid:
            return jwk  # type: ignore

    raise OidcIdTokenValidationError(f"No JWKS key found for kid: {kid}.")


def validate_id_token(
    id_token: str,
    matching_jwk: JsonDict,
    expected_nonce: str,
) -> JsonDict:
    """Validate the ID token signature and important claims.

    This validates the JWT signature using the public key from JWKS and checks
    core OIDC claims required by this demo: ``iss``, ``aud``, ``exp``, an
    ``nonce``.

    :param id_token: Encoded ID token received from Keycloak.
    :type id_token: str
    :param matching_jwk: Public JSON Web Key matching the token ``kid``.
    :type matching_jwk: JsonDict
    :param expected_nonce: Nonce generated before redirecting to Keycloak.
    :type expected_nonce: str
    :raises OidcIdTokenValidationError: If signature or claim validation fails.
    :returns: Verified ID token claims.
    :rtype: JsonDict
    """

    try:
        public_key = RSAAlgorithm.from_jwk(json.dumps(matching_jwk))
    except (TypeError, ValueError, PyJWKClientError) as exc:
        raise OidcIdTokenValidationError("Could not construct public key from JWK.") from exc

    try:
        claims: JsonDict = jwt.decode(
            id_token,
            key=public_key,
            algorithms=["RS256"],
            audience=settings.OIDC_CLIENT_ID,
            issuer=settings.OIDC_EXPECTED_ISSUER,
            options={
                "require": ["iss", "aud", "exp", "sub"],
            },
        )
    except jwt.PyJWTError as exc:
        raise OidcIdTokenValidationError(f"ID token validation failed: {exc}") from exc

    token_nonce = str(claims.get("nonce", ""))

    if not token_nonce:
        raise OidcIdTokenValidationError("ID token does not contain a nonce claim.")

    if token_nonce != expected_nonce:
        raise OidcIdTokenValidationError("ID token nonce does not match the stored nonce.")

    return claims
