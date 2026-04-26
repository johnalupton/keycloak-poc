#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
ENV_FILE="${PROJECT_ROOT}/.env.dev"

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

echo "Creating realm: ${KEYCLOAK_REALM}"

REALM_STATUS="$(
  curl --show-error --silent \
    --output /tmp/keycloak-create-realm-response.json \
    --write-out "%{http_code}" \
    --request POST "${KEYCLOAK_EXTERNAL_BASE_URL}/admin/realms" \
    --header "Authorization: Bearer ${ACCESS_TOKEN}" \
    --header "Content-Type: application/json" \
    --data-binary @- <<EOF
{
  "realm": "${KEYCLOAK_REALM}",
  "enabled": true
}
EOF
)"

cat /tmp/keycloak-create-realm-response.json
echo

if [ "${REALM_STATUS}" != "201" ] && [ "${REALM_STATUS}" != "409" ]; then
  echo "Unexpected realm creation status: ${REALM_STATUS}"
  exit 1
fi

if [ "${REALM_STATUS}" = "409" ]; then
  echo "Realm already exists: ${KEYCLOAK_REALM}"
fi

echo "Creating user: ${KEYCLOAK_DEMO_USERNAME}"

USER_STATUS="$(
  curl --show-error --silent \
    --output /tmp/keycloak-create-user-response.json \
    --write-out "%{http_code}" \
    --request POST "${KEYCLOAK_EXTERNAL_BASE_URL}/admin/realms/${KEYCLOAK_REALM}/users" \
    --header "Authorization: Bearer ${ACCESS_TOKEN}" \
    --header "Content-Type: application/json" \
    --data-binary @- <<EOF
{
  "username": "${KEYCLOAK_DEMO_USERNAME}",
  "email": "${KEYCLOAK_DEMO_EMAIL}",
  "firstName": "${KEYCLOAK_DEMO_FIRST_NAME}",
  "lastName": "${KEYCLOAK_DEMO_LAST_NAME}",
  "enabled": true,
  "emailVerified": true
}
EOF
)"

cat /tmp/keycloak-create-user-response.json
echo

if [ "${USER_STATUS}" != "201" ] && [ "${USER_STATUS}" != "409" ]; then
  echo "Unexpected user creation status: ${USER_STATUS}"
  exit 1
fi

if [ "${USER_STATUS}" = "409" ]; then
  echo "User already exists: ${KEYCLOAK_DEMO_USERNAME}"
fi

echo "Looking up user ID for: ${KEYCLOAK_DEMO_USERNAME}"

USER_LOOKUP_RESPONSE="$(
  curl --fail-with-body --show-error --silent \
    --request GET "${KEYCLOAK_EXTERNAL_BASE_URL}/admin/realms/${KEYCLOAK_REALM}/users?username=${KEYCLOAK_DEMO_USERNAME}&exact=true" \
    --header "Authorization: Bearer ${ACCESS_TOKEN}"
)"

echo "${USER_LOOKUP_RESPONSE}"

USER_ID="$(
  python -c '
import json
import sys

payload = json.load(sys.stdin)

if not payload:
    raise SystemExit("No matching Keycloak user found.")

print(payload[0]["id"])
' <<< "${USER_LOOKUP_RESPONSE}"
)"

echo "Setting password for user ID: ${USER_ID}"

PASSWORD_STATUS="$(
  curl --show-error --silent \
    --output /tmp/keycloak-reset-password-response.json \
    --write-out "%{http_code}" \
    --request PUT "${KEYCLOAK_EXTERNAL_BASE_URL}/admin/realms/${KEYCLOAK_REALM}/users/${USER_ID}/reset-password" \
    --header "Authorization: Bearer ${ACCESS_TOKEN}" \
    --header "Content-Type: application/json" \
    --data-binary @- <<EOF
{
  "type": "password",
  "value": "${KEYCLOAK_DEMO_PASSWORD}",
  "temporary": false
}
EOF
)"

cat /tmp/keycloak-reset-password-response.json
echo

if [ "${PASSWORD_STATUS}" != "204" ]; then
  echo "Unexpected password reset status: ${PASSWORD_STATUS}"
  exit 1
fi

echo "Keycloak realm and demo user are ready."
