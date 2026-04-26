from django.apps import AppConfig


class KeycloakDemoConfig(AppConfig):
    """Application configuration for the Keycloak demo navigation app.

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
    name = "keycloak_demo"
    label = "keycloak_demo"
    verbose_name = "Keycloak Demo"
