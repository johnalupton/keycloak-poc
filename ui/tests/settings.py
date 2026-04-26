import os
import secrets

os.environ["SECRET_KEY"] = secrets.token_hex(20)
os.environ["DJANGO_ALLOWED_HOSTS"] = ""
os.environ["SQL_ENGINE"] = ""
os.environ["POSTGRES_DB"] = ""
os.environ["POSTGRES_USER"] = ""
os.environ["POSTGRES_PASSWORD"] = ""
os.environ["POSTGRES_HOST"] = ""
os.environ["POSTGRES_PORT"] = ""
os.environ["KC_BOOTSTRAP_ADMIN_USERNAME"] = ""
os.environ["KC_BOOTSTRAP_ADMIN_PASSWORD"] = ""


os.environ["KC_HTTP_ENABLED"] = ""
os.environ["KC_HTTP_PORT"] = ""
os.environ["KC_HOSTNAME"] = ""
os.environ["KC_HEALTH_ENABLED"] = ""
os.environ["KC_HTTP_MANAGEMENT_HEALTH_ENABLED"] = ""
os.environ["KC_HTTP_MANAGEMENT_PORT"] = ""
os.environ["KC_HOSTNAME_BACKCHANNEL_DYNAMIC"] = ""


os.environ["KEYCLOAK_EXTERNAL_BASE_URL"] = ""
os.environ["KEYCLOAK_INTERNAL_BASE_URL"] = ""
os.environ["KEYCLOAK_REALM"] = ""
os.environ["OIDC_CLIENT_ID"] = ""
os.environ["OIDC_CLIENT_SECRET"] = ""
os.environ["OIDC_REDIRECT_URI"] = ""
os.environ["OIDC_SCOPES"] = ""


from keycloak.settings import *  # noqa

STORAGES = {
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}


# overwriting the default database settings to use sqlite in-memory for testing
DATABASES = {  # type: ignore
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}
