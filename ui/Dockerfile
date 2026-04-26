FROM public.ecr.aws/amazonlinux/amazonlinux:2023

# Install Python 3.13 and necessary build tools
RUN dnf install -y \
    python3.13 \
    python3.13-pip \
    python3.13-devel \
    nmap-ncat \
    shadow-utils \
    wget && \
    dnf clean all

# Set Python 3.13 as the default
RUN alternatives --install /usr/bin/python python /usr/bin/python3.13 100 && \
    alternatives --install /usr/bin/python3 python3 /usr/bin/python3.13 100 && \
    ln -sf /usr/bin/python3.13 /usr/bin/env

# Verify Python is set correctly
RUN python --version && python -m pip --version

# Install Poetry globally
RUN python -m pip install poetry==2.3.4
ENV POETRY_VIRTUALENVS_CREATE=false
RUN poetry --version

RUN groupadd -r app && useradd -r -g app -m app

# Set working directory
WORKDIR /usr/src
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Copy and install dependencies
COPY ./pyproject.toml ./poetry.lock* /usr/src/
RUN poetry install --no-interaction --no-root --no-ansi

COPY --chown=app:app ./ /usr/src/

RUN mkdir -p /usr/src/staticfiles
RUN mkdir -p /usr/src/static
RUN chown -R app:app /usr/src/staticfiles /usr/src/static


# Entry point
COPY entrypoint.sh /usr/src/
RUN chmod +x /usr/src/entrypoint.sh
RUN chown app:app /usr/src/entrypoint.sh

USER app

ENTRYPOINT ["/usr/src/entrypoint.sh"]
CMD ["python", "manage.py", "runserver", "0.0.0.0:28000"]
