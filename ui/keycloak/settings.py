import os
import socket
import sys
from pathlib import Path
from urllib.parse import urlparse

# Build paths
BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent


SECRET_KEY = os.environ["SECRET_KEY"]

DEBUG = bool(int(os.environ.get("DEBUG", "0")))
DEBUG_DJANGO_REQUESTS = bool(int(os.environ.get("DEBUG_DJANGO_REQUESTS", "0")))
DEBUG_DJANGO = bool(int(os.environ.get("DEBUG_DJANGO", "0")))

ALLOWED_HOSTS = [h.strip() for h in os.environ["DJANGO_ALLOWED_HOSTS"].split(",") if h.strip()]
ALLOWED_HOSTS.append(socket.gethostbyname(socket.gethostname()))

if not DEBUG and "*" in ALLOWED_HOSTS:
    raise RuntimeError("Wildcard '*' not allowed in DJANGO_ALLOWED_HOSTS when DEBUG=False")

LOGIN_URL = "/oidc/login/"

# Application definition
INSTALLED_APPS = [
    # Django core
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    # Third-party
    "rest_framework",
    "corsheaders",
    "django_filters",
    "drf_spectacular",
    # Custom
    "oidc_client.apps.OidcClientConfig",
    "keycloak_demo.apps.KeycloakDemoConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


CSRF_TRUSTED_ORIGINS: list[str] = []

if DEBUG:
    CSRF_TRUSTED_ORIGINS.append("http://localhost")

if domain_url := os.getenv("UI_URL"):
    CSRF_TRUSTED_ORIGINS.append(domain_url)


def _validate_origins(origins: list[str], var_name: str) -> None:
    for origin in origins:
        parsed = urlparse(origin)
        if not parsed.scheme or not parsed.netloc:
            raise RuntimeError(
                f"{var_name} contains invalid origin '{origin}'. "
                "Must include scheme and domain (e.g. https://example.com)."
            )


_validate_origins(CSRF_TRUSTED_ORIGINS, "CSRF_TRUSTED_ORIGINS")


ROOT_URLCONF = "keycloak.urls"


TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
            ],
        },
    },
]

WSGI_APPLICATION = "keycloak.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": os.environ["SQL_ENGINE"],
        "NAME": os.environ["POSTGRES_DB"],
        "USER": os.environ["POSTGRES_USER"],
        "PASSWORD": os.environ["POSTGRES_PASSWORD"],
        "HOST": os.environ["POSTGRES_HOST"],
        "PORT": os.environ["POSTGRES_PORT"],
        "ATOMIC_REQUESTS": True,
    }
}


LANGUAGE_CODE = "en-gb"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

# Global static files (like a site-wide logo.png)
STATICFILES_DIRS = [
    BASE_DIR / "static",
]


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CORS_ALLOWED_ORIGINS = [
    origin.strip() for origin in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",") if origin.strip()
]

_validate_origins(CORS_ALLOWED_ORIGINS, "CORS_ALLOWED_ORIGINS")

CORS_ALLOW_CREDENTIALS = True

if CORS_ALLOW_CREDENTIALS and "*" in CORS_ALLOWED_ORIGINS:
    raise RuntimeError("CORS_ALLOW_CREDENTIALS=True cannot be used with wildcard '*' in CORS_ALLOWED_ORIGINS")


ENABLE_HTTPS_SECURITY = bool(int(os.environ.get("ENABLE_HTTPS_SECURITY", "0")))


if ENABLE_HTTPS_SECURITY:
    CSRF_COOKIE_SECURE = True
    CSRF_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = True
    SECURE_REDIRECT_EXEMPT = [r"^health/$"]
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    USE_X_FORWARDED_HOST = True


# keycloak
KEYCLOAK_EXTERNAL_BASE_URL = os.environ["KEYCLOAK_EXTERNAL_BASE_URL"].rstrip("/")
KEYCLOAK_INTERNAL_BASE_URL = os.environ["KEYCLOAK_INTERNAL_BASE_URL"].rstrip("/")
KEYCLOAK_REALM = os.environ["KEYCLOAK_REALM"]

OIDC_CLIENT_ID = os.environ["OIDC_CLIENT_ID"]
OIDC_CLIENT_SECRET = os.environ["OIDC_CLIENT_SECRET"]
OIDC_REDIRECT_URI = os.environ["OIDC_REDIRECT_URI"]
OIDC_SCOPES = os.environ["OIDC_SCOPES"]

OIDC_DISCOVERY_URL = f"{KEYCLOAK_INTERNAL_BASE_URL}/realms/{KEYCLOAK_REALM}/.well-known/openid-configuration"

OIDC_EXPECTED_ISSUER = f"{KEYCLOAK_EXTERNAL_BASE_URL}/realms/{KEYCLOAK_REALM}"
# END KEYCLOAK


# REST Framework configuration
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.FormParser",
        "rest_framework.parsers.MultiPartParser",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

# Add browsable API renderer in debug mode
if DEBUG:
    REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] = [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ]

# API Documentation (drf-spectacular)
SPECTACULAR_SETTINGS = {
    "TITLE": "Django API",
    "DESCRIPTION": "REST API documentation",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SCHEMA_PATH_PREFIX": r"/api/v[0-9]",
}

# Logging configuration
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "%(asctime)s [%(levelname)s] %(module)s.%(funcName)s:%(lineno)d - %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
        "simple": {
            "format": "%(levelname)s %(name)s - %(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "stream": sys.stdout,
            "formatter": "verbose",
        },
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": "DEBUG" if DEBUG_DJANGO else "INFO",
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console"],
            "level": "DEBUG" if DEBUG_DJANGO_REQUESTS else "WARNING",
            "propagate": False,
        },
        "ui": {
            "handlers": ["console"],
            "level": "DEBUG" if DEBUG else "INFO",
            "propagate": False,
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "DEBUG" if DEBUG else "WARNING",
    },
}
