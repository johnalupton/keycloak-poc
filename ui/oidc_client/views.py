import json
import secrets

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from oidc_client.authorisation import build_authorisation_url
from oidc_client.discovery import OidcDiscoveryError, load_discovery_document
from oidc_client.id_token import (
    OidcIdTokenValidationError,
    find_matching_jwk,
    get_unverified_id_token_header,
    load_jwks,
    validate_id_token,
)
from oidc_client.token_exchange import (
    OidcTokenExchangeError,
    build_token_request_preview,
    exchange_authorisation_code,
)


def discovery_view(request: HttpRequest) -> HttpResponse:
    """Show the Keycloak OIDC discovery document.

    Discovery answers where the provider's important OIDC endpoints are.

    :param request: Incoming Django HTTP request.
    :type request: HttpRequest
    :returns: Rendered discovery page.
    :rtype: HttpResponse
    """

    discovery_document = None
    discovery_document_json = ""
    error_message = ""

    try:
        discovery_document = load_discovery_document()
        discovery_document_json = json.dumps(discovery_document, indent=2, sort_keys=True)
    except OidcDiscoveryError as exc:
        error_message = str(exc)

    return render(
        request,
        "oidc_client/discovery.html",
        {
            "discovery_document": discovery_document,
            "discovery_document_json": discovery_document_json,
            "error_message": error_message,
        },
    )


def login_view(request: HttpRequest) -> HttpResponse:
    """Prepare the OIDC login request.

    This view generates ``state`` and ``nonce``, stores them in the local Django
    session, and builds the Keycloak authorisation URL. It deliberately does not
    redirect automatically because this repo is a learning resource.

    :param request: Incoming Django HTTP request.
    :type request: HttpRequest
    :returns: Rendered login preparation page.
    :rtype: HttpResponse
    """

    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)

    request.session["oidc_state"] = state
    request.session["oidc_nonce"] = nonce

    authorisation_url = ""
    error_message = ""

    try:
        discovery_document = load_discovery_document()
        authorisation_url = build_authorisation_url(
            discovery_document=discovery_document,
            state=state,
            nonce=nonce,
        )
    except OidcDiscoveryError as exc:
        error_message = str(exc)

    return render(
        request,
        "oidc_client/login.html",
        {
            "state": state,
            "nonce": nonce,
            "authorisation_url": authorisation_url,
            "error_message": error_message,
        },
    )


def callback_view(request: HttpRequest) -> HttpResponse:
    """Inspect and validate the OIDC callback from Keycloak.

    This view receives the front-channel callback from Keycloak. It deliberately
    does not exchange the authorisation code for tokens yet. Instead, it shows
    the returned parameters and validates that the returned ``state`` matches
    the ``state`` stored in the local Django session before redirecting to
    Keycloak.

    :param request: Incoming Django HTTP request.
    :type request: HttpRequest
    :returns: Rendered callback inspection page.
    :rtype: HttpResponse
    """

    code = request.GET.get("code", "")
    returned_state = request.GET.get("state", "")
    returned_issuer = request.GET.get("iss", "")
    returned_session_state = request.GET.get("session_state", "")
    error = request.GET.get("error", "")
    error_description = request.GET.get("error_description", "")

    stored_state = str(request.session.get("oidc_state", ""))
    state_matches = bool(returned_state and stored_state and secrets.compare_digest(returned_state, stored_state))

    has_code = bool(code)
    has_error = bool(error)
    callback_is_valid = has_code and state_matches and not has_error

    if callback_is_valid:
        request.session["oidc_authorisation_code"] = code
        request.session["oidc_callback_issuer"] = returned_issuer
        request.session["oidc_keycloak_session_state"] = returned_session_state

    callback_parameters = {
        "code": code,
        "state": returned_state,
        "iss": returned_issuer,
        "session_state": returned_session_state,
        "error": error,
        "error_description": error_description,
    }

    callback_parameters_json = json.dumps(
        callback_parameters,
        indent=2,
        sort_keys=True,
    )

    return render(
        request,
        "oidc_client/callback.html",
        {
            "code": code,
            "returned_state": returned_state,
            "stored_state": stored_state,
            "state_matches": state_matches,
            "has_code": has_code,
            "has_error": has_error,
            "error": error,
            "error_description": error_description,
            "returned_issuer": returned_issuer,
            "returned_session_state": returned_session_state,
            "callback_is_valid": callback_is_valid,
            "callback_parameters_json": callback_parameters_json,
        },
    )


def me_view(request: HttpRequest) -> HttpResponse:
    """Show locally stored authenticated OIDC claims.

    This view reads verified OIDC claims from the local Django session. These
    claims are only stored after ID token signature and claim validation
    succeeds.

    :param request: Incoming Django HTTP request.
    :type request: HttpRequest
    :returns: Rendered local claims page.
    :rtype: HttpResponse
    """

    claims = request.session.get("oidc_claims")
    claims_json = ""

    if claims:
        claims_json = json.dumps(
            claims,
            indent=2,
            sort_keys=True,
        )

    return render(
        request,
        "oidc_client/me.html",
        {
            "claims": claims,
            "claims_json": claims_json,
        },
    )


def logout_view(request: HttpRequest) -> HttpResponse:
    """Clear the local Django session.

    This endpoint performs local logout only. It clears Django's local session
    but does not yet clear the user's Keycloak SSO session.

    :param request: Incoming Django HTTP request.
    :type request: HttpRequest
    :returns: Rendered local logout page.
    :rtype: HttpResponse
    """

    had_claims = bool(request.session.get("oidc_claims"))
    had_id_token = bool(request.session.get("oidc_id_token"))

    request.session.flush()

    return render(
        request,
        "oidc_client/logout.html",
        {
            "had_claims": had_claims,
            "had_id_token": had_id_token,
        },
    )


def token_exchange_view(request: HttpRequest) -> HttpResponse:
    """Exchange the authorisation code for tokens.

    This view performs the OIDC back-channel token exchange. It deliberately
    displays the request shape and response so the protocol step is visible.

    :param request: Incoming Django HTTP request.
    :type request: HttpRequest
    :returns: Rendered token exchange page.
    :rtype: HttpResponse
    """

    code = str(request.session.get("oidc_authorisation_code", ""))

    error_message = ""
    token_request_preview_json = ""
    token_response = None
    token_response_json = ""
    token_response_keys: list[str] = []
    id_token = ""
    access_token = ""

    if not code:
        error_message = "No authorisation code found in the Django session. " "Start the login flow again."
    else:
        try:
            discovery_document = load_discovery_document()

            token_request_preview = build_token_request_preview(
                discovery_document=discovery_document,
                code=code,
            )
            token_request_preview_json = json.dumps(
                token_request_preview,
                indent=2,
                sort_keys=True,
            )

            token_response = exchange_authorisation_code(
                discovery_document=discovery_document,
                code=code,
            )

            token_response_keys = sorted(token_response.keys())

            id_token = str(token_response.get("id_token") or "")
            access_token = str(token_response.get("access_token") or "")

            if not id_token:
                error_message = (
                    "Token exchange succeeded, but Keycloak did not return an "
                    "id_token. Check that the authorisation request includes "
                    "scope=openid and that the Keycloak client is an OpenID "
                    "Connect client using the standard flow."
                )
            else:

                id_token = str(token_response.get("id_token") or "")
                access_token = str(token_response.get("access_token") or "")
                refresh_token = str(token_response.get("refresh_token") or "")

                if not id_token:
                    error_message = "Token exchange succeeded, but Keycloak did not return an ID token."
                else:
                    request.session["oidc_id_token"] = id_token
                    request.session["oidc_access_token"] = access_token
                    request.session["oidc_refresh_token"] = refresh_token
                    request.session["oidc_token_type"] = str(token_response.get("token_type") or "")
                    request.session["oidc_scope"] = str(token_response.get("scope") or "")
                    request.session["oidc_expires_in"] = int(token_response.get("expires_in") or 0)
                    request.session.modified = True
                    request.session.save()

            token_response_json = json.dumps(
                token_response,
                indent=2,
                sort_keys=True,
            )

        except (OidcDiscoveryError, OidcTokenExchangeError) as exc:
            error_message = str(exc)

    return render(
        request,
        "oidc_client/token_exchange.html",
        {
            "code": code,
            "error_message": error_message,
            "token_request_preview_json": token_request_preview_json,
            "token_response": token_response,
            "token_response_json": token_response_json,
            "token_response_keys": token_response_keys,
            "id_token": id_token,
            "access_token": access_token,
        },
    )


def validate_id_token_view(request: HttpRequest) -> HttpResponse:
    """Validate the ID token signature and claims.

    This view loads Keycloak's JWKS document, selects the public key matching the
    ID token ``kid``, validates the token signature, validates important claims,
    and stores verified claims in the local Django session.

    :param request: Incoming Django HTTP request.
    :type request: HttpRequest
    :returns: Rendered ID token validation page.
    :rtype: HttpResponse

    :raises OidcIdTokenValidationError: Invalid token
    """

    id_token = str(request.session.get("oidc_id_token", ""))
    expected_nonce = str(request.session.get("oidc_nonce", ""))

    session_debug = {
        "session_key": request.session.session_key,
        "session_keys": sorted(request.session.keys()),
        "has_oidc_authorisation_code": bool(request.session.get("oidc_authorisation_code")),
        "has_oidc_id_token": bool(request.session.get("oidc_id_token")),
        "has_oidc_access_token": bool(request.session.get("oidc_access_token")),
        "has_oidc_refresh_token": bool(request.session.get("oidc_refresh_token")),
        "has_oidc_nonce": bool(request.session.get("oidc_nonce")),
        "id_token_length": len(id_token),
        "expected_nonce_length": len(expected_nonce),
    }

    error_message = ""
    token_header = None
    token_header_json = ""
    jwks = None
    jwks_json = ""
    matching_jwk = None
    matching_jwk_json = ""
    verified_claims = None
    verified_claims_json = ""

    if not id_token:
        error_message = "No ID token found in the Django session. " "Complete the token exchange step first."
    elif not expected_nonce:
        error_message = "No nonce found in the Django session. " "Start the login flow again."
    else:
        try:
            discovery_document = load_discovery_document()

            token_header = get_unverified_id_token_header(id_token)
            token_header_json = json.dumps(
                token_header,
                indent=2,
                sort_keys=True,
            )

            kid = str(token_header.get("kid", ""))

            if not kid:
                raise OidcIdTokenValidationError("ID token header does not contain a kid.")

            jwks = load_jwks(discovery_document)
            jwks_json = json.dumps(
                jwks,
                indent=2,
                sort_keys=True,
            )

            matching_jwk = find_matching_jwk(
                jwks=jwks,
                kid=kid,
            )
            matching_jwk_json = json.dumps(
                matching_jwk,
                indent=2,
                sort_keys=True,
            )

            verified_claims = validate_id_token(
                id_token=id_token,
                matching_jwk=matching_jwk,
                expected_nonce=expected_nonce,
            )

            request.session["oidc_claims"] = verified_claims
            request.session.modified = True
            request.session.save()

            verified_claims_json = json.dumps(
                verified_claims,
                indent=2,
                sort_keys=True,
            )

        except (OidcDiscoveryError, OidcIdTokenValidationError) as exc:
            error_message = str(exc)

    return render(
        request,
        "oidc_client/validate_id_token.html",
        {
            "id_token": id_token,
            "expected_nonce": expected_nonce,
            "session_debug_json": json.dumps(
                session_debug,
                indent=2,
                sort_keys=True,
            ),
            "error_message": error_message,
            "token_header": token_header,
            "token_header_json": token_header_json,
            "jwks": jwks,
            "jwks_json": jwks_json,
            "matching_jwk": matching_jwk,
            "matching_jwk_json": matching_jwk_json,
            "verified_claims": verified_claims,
            "verified_claims_json": verified_claims_json,
        },
    )
