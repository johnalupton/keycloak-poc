#!/bin/sh

set -e

if [ "$DATABASE" = "postgres" ]; then
    echo "Waiting for PostgreSQL at $POSTGRES_HOST:$POSTGRES_PORT..."

    while ! nc -z "$POSTGRES_HOST" "$POSTGRES_PORT"; do
        sleep 0.1
    done

    python ./manage.py migrate
    python ./manage.py collectstatic --noinput

    echo "PostgreSQL is available."
fi

exec "$@"
