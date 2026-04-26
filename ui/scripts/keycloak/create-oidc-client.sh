#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${SCRIPT_DIR}/../../.env.dev"

if [ ! -f "${ENV_FILE}" ]; then
  echo "Missing environment file: ${ENV_FILE}"
  exit 1
fi

set -a
source "${ENV_FILE}"
set +a

echo "Requesting Keycloak admin access token."

TOKEN_RESPONSE="$(
  curl --fail-with-body --show-error --silent \
    --request POST "${KEYCLOAK_EXTERNAL_BASE_URL}/realms/master/protocol/openid-connect/token" \
    --header "Content-Type: application/x-www-form-urlencoded" \
    --data-urlencode "client_id=admin-cli" \
    --data-urlencode "username=${KC_BOOTSTRAP_ADMIN_USERNAME}" \
    --data-urlencode "password=${KC_BOOTSTRAP_ADMIN_PASSWORD}" \
    --data-urlencode "grant_type=password"
)"

ACCESS_TOKEN="$(
  python -c '
import json
import sys

payload = json.load(sys.stdin)
print(payload["access_token"])
' <<< "${TOKEN_RESPONSE}"
)"

echo "Looking up OIDC client: ${OIDC_CLIENT_ID}"

CLIENT_LOOKUP_RESPONSE="$(
  curl --fail-with-body --show-error --silent \
    --request GET "${KEYCLOAK_EXTERNAL_BASE_URL}/admin/realms/${KEYCLOAK_REALM}/clients?clientId=${OIDC_CLIENT_ID}" \
    --header "Authorization: Bearer ${ACCESS_TOKEN}"
)"

CLIENT_ID="$(
  python -c '
import json
import sys

payload = json.load(sys.stdin)
if not payload:
    print("")
else:
    print(payload[0]["id"])
' <<< "${CLIENT_LOOKUP_RESPONSE}"
)"

CLIENT_PAYLOAD="$(
  python -c '
import json
import os

payload = {
    "clientId": os.environ["OIDC_CLIENT_ID"],
    "name": os.environ["OIDC_CLIENT_NAME"],
    "enabled": True,
    "protocol": "openid-connect",
    "publicClient": False,
    "bearerOnly": False,
    "standardFlowEnabled": True,
    "implicitFlowEnabled": False,
    "directAccessGrantsEnabled": False,
    "serviceAccountsEnabled": False,
    "authorizationServicesEnabled": False,
    "secret": os.environ["OIDC_CLIENT_SECRET"],
    "rootUrl": os.environ["OIDC_ROOT_URL"],
    "baseUrl": os.environ["OIDC_HOME_URL"],
    "redirectUris": [
        os.environ["OIDC_REDIRECT_URI"],
    ],
    "webOrigins": [
        os.environ["OIDC_WEB_ORIGIN"],
    ],
    "attributes": {
        "post.logout.redirect.uris": os.environ["OIDC_POST_LOGOUT_REDIRECT_URI"],
    },
}

print(json.dumps(payload))
'
)"

if [ -z "${CLIENT_ID}" ]; then
  echo "Creating OIDC client: ${OIDC_CLIENT_ID}"

  CLIENT_STATUS="$(
    curl --show-error --silent \
      --output /tmp/keycloak-create-client-response.json \
      --write-out "%{http_code}" \
      --request POST "${KEYCLOAK_EXTERNAL_BASE_URL}/admin/realms/${KEYCLOAK_REALM}/clients" \
      --header "Authorization: Bearer ${ACCESS_TOKEN}" \
      --header "Content-Type: application/json" \
      --data-binary "${CLIENT_PAYLOAD}"
  )"

  cat /tmp/keycloak-create-client-response.json
  echo

  if [ "${CLIENT_STATUS}" != "201" ]; then
    echo "Unexpected client creation status: ${CLIENT_STATUS}"
    exit 1
  fi

  echo "OIDC client created."
else
  echo "Updating existing OIDC client UUID: ${CLIENT_ID}"

  CLIENT_STATUS="$(
    curl --show-error --silent \
      --output /tmp/keycloak-update-client-response.json \
      --write-out "%{http_code}" \
      --request PUT "${KEYCLOAK_EXTERNAL_BASE_URL}/admin/realms/${KEYCLOAK_REALM}/clients/${CLIENT_ID}" \
      --header "Authorization: Bearer ${ACCESS_TOKEN}" \
      --header "Content-Type: application/json" \
      --data-binary "${CLIENT_PAYLOAD}"
  )"

  cat /tmp/keycloak-update-client-response.json
  echo

  if [ "${CLIENT_STATUS}" != "204" ]; then
    echo "Unexpected client update status: ${CLIENT_STATUS}"
    exit 1
  fi

  echo "OIDC client updated."
fi

echo "Verifying OIDC client secret."

CLIENT_LOOKUP_RESPONSE="$(
  curl --fail-with-body --show-error --silent \
    --request GET "${KEYCLOAK_EXTERNAL_BASE_URL}/admin/realms/${KEYCLOAK_REALM}/clients?clientId=${OIDC_CLIENT_ID}" \
    --header "Authorization: Bearer ${ACCESS_TOKEN}"
)"

CLIENT_ID="$(
  python -c '
import json
import sys

payload = json.load(sys.stdin)
if not payload:
    raise SystemExit("No matching Keycloak client found after create/update.")

print(payload[0]["id"])
' <<< "${CLIENT_LOOKUP_RESPONSE}"
)"

SECRET_RESPONSE="$(
  curl --fail-with-body --show-error --silent \
    --request GET "${KEYCLOAK_EXTERNAL_BASE_URL}/admin/realms/${KEYCLOAK_REALM}/clients/${CLIENT_ID}/client-secret" \
    --header "Authorization: Bearer ${ACCESS_TOKEN}"
)"

echo "${SECRET_RESPONSE}"

ACTUAL_SECRET="$(
  python -c '
import json
import sys

payload = json.load(sys.stdin)
print(payload["value"])
' <<< "${SECRET_RESPONSE}"
)"

if [ "${ACTUAL_SECRET}" != "${OIDC_CLIENT_SECRET}" ]; then
  echo "Client secret mismatch."
  exit 1
fi

echo "Keycloak OIDC client is ready."
