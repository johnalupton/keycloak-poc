from django.apps import AppConfig


class OidcClientConfig(AppConfig):
    """Application configuration for the OIDC client demo app.

    .. attribute:: default_auto_field
       :type: str

       Default primary key field type for models created in this app.

    .. attribute:: name
       :type: str

       Full Python import path for the app.

    .. attribute:: label
       :type: str

       Short Django app label.

    .. attribute:: verbose_name
       :type: str

       Human-readable app name.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "oidc_client"
    label = "oidc_client"
    verbose_name = "OIDC Client"
