# keycloak-poc

# Django + Keycloak OIDC Demo

Minimal Django + Keycloak learning repo for understanding OpenID Connect from the client/relying-party side.

The demo shows Django acting as an OIDC client and Keycloak acting as the identity provider and authorisation server.

## What this does

This project demonstrates the OIDC authorisation code flow step by step:

1. Django loads Keycloak OIDC discovery metadata.
2. Django generates `state` and `nonce`.
3. Django builds a Keycloak authorisation URL.
4. The browser is sent to Keycloak.
5. Keycloak authenticates the user.
6. Keycloak redirects back to Django with an authorisation code.
7. Django validates the returned `state`.
8. Django exchanges the code for tokens using Keycloak's token endpoint.
9. Django loads JWKS from Keycloak.
10. Django validates the ID token signature and claims.
11. Django stores verified claims in its local session.
12. `/oidc/me/` shows the authenticated subject claims.

The demo deliberately exposes each step as a separate page so the protocol journey is visible.

## Local architecture

Keycloak runs in Docker.

Django runs as the local web service.

Typical local URLs:

```text
Django:   http://localhost:28000
Keycloak: http://localhost:28080
pgAdmin:  http://localhost:25055
```

The Keycloak realm used by this demo is:

```text
test-realm
```

The demo Keycloak user is:

```text
username: alice
password: password
```

The Django OIDC client is:

```text
django-oidc-client
```

## Django apps

```text
keycloak_demo
```

Provides the simple home page.

```text
oidc_client
```

Contains the OIDC learning flow.

Important routes:

```text
/
/oidc/discovery/
/oidc/login/
/oidc/callback/
/oidc/token-exchange/
/oidc/validate-id-token/
/oidc/me/
/oidc/logout/
```

## Environment

Create `.env.dev` with the required Django, database, Keycloak, and OIDC values.

Important OIDC/Keycloak values:

```env
KEYCLOAK_EXTERNAL_BASE_URL=http://localhost:28080
KEYCLOAK_INTERNAL_BASE_URL=http://keycloak:28080
KEYCLOAK_REALM=test-realm

KC_BOOTSTRAP_ADMIN_USERNAME=admin
KC_BOOTSTRAP_ADMIN_PASSWORD=admin
KC_HTTP_ENABLED=true
KC_HTTP_PORT=28080
KC_HOSTNAME=http://localhost:28080
KC_HOSTNAME_BACKCHANNEL_DYNAMIC=true
KC_HEALTH_ENABLED=true
KC_HTTP_MANAGEMENT_HEALTH_ENABLED=true
KC_HTTP_MANAGEMENT_PORT=28090

OIDC_CLIENT_ID=django-oidc-client
OIDC_CLIENT_SECRET=change-this-local-demo-secret
OIDC_CLIENT_NAME=Django OIDC Client

OIDC_ROOT_URL=http://localhost:28000
OIDC_HOME_URL=${OIDC_ROOT_URL}/
OIDC_REDIRECT_URI=${OIDC_ROOT_URL}/oidc/callback/
OIDC_POST_LOGOUT_REDIRECT_URI=${OIDC_ROOT_URL}/
OIDC_WEB_ORIGIN=${OIDC_ROOT_URL}

OIDC_SCOPES=openid email profile

KEYCLOAK_DEMO_USERNAME=alice
KEYCLOAK_DEMO_EMAIL=alice@example.com
KEYCLOAK_DEMO_FIRST_NAME=Alice
KEYCLOAK_DEMO_LAST_NAME=Example
KEYCLOAK_DEMO_PASSWORD=password
```

`KEYCLOAK_EXTERNAL_BASE_URL` is used by the browser and host-side scripts.

`KEYCLOAK_INTERNAL_BASE_URL` is used by Django inside Docker when it talks to the Keycloak container.

## Makefile commands

Build the Docker images:

```bash
make build
```

Start the containers:

```bash
make up
```

Run Django migrations:

```bash
make migrate
```

Create the Keycloak realm and demo user:

```bash
make keycloak-user-and-realm
```

Create or update the Keycloak OIDC client:

```bash
make keycloak-oidc-client
```

Open a shell in the Django container:

```bash
make shell
```

Open the Django shell:

```bash
make dshell
```

Stop the web container:

```bash
make stop
```

Bring all containers down:

```bash
make down
```

Delete containers and volumes:

```bash
make down-delete
```

## First-time setup

Run:

```bash
make build
make up
make migrate
make keycloak-user-and-realm
make keycloak-oidc-client
```

Then open:

```text
http://localhost:28000
```

## Demo journey

Start here:

```text
http://localhost:28000/oidc/discovery/
```

Then follow the pages in order:

```text
/oidc/discovery/
/oidc/login/
/oidc/callback/
/oidc/token-exchange/
/oidc/validate-id-token/
/oidc/me/
```

When redirected to Keycloak, log in with:

```text
alice / password
```

## Key concepts

Discovery answers:

```text
Where are the provider endpoints?
```

JWKS answers:

```text
Which public key verifies this token?
```

The ID token proves the authenticated identity after Django validates:

```text
signature
iss
aud
exp
nonce
```

Django does not collect the Keycloak password. Keycloak authenticates the user, and Django creates its own local session only after validating the ID token.
