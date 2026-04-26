import logging

from django.db import connection
from django.http import HttpRequest, JsonResponse

logger = logging.getLogger(__name__)


def health(request: HttpRequest) -> JsonResponse:
    try:
        connection.ensure_connection()
        db_ok = True
        db_status = "OK"
        logger.info("Healthcheck OK")
    except Exception as e:
        db_ok = False
        db_status = str(e)
        logger.error(e)

    status = 200 if db_ok else 503

    return JsonResponse(
        {"db_healthy": db_ok, "db_status": db_status},
        status=status,
    )
