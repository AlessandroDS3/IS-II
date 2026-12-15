# Imagen de la base de datos: el esquema y los datos iniciales se cargan solo en el primer arranque.
FROM mysql:8.0 AS base-datos
# Sin esto, el cliente de la imagen lee los scripts como latin1 y daña las tildes.
RUN printf '[mysql]\ndefault-character-set=utf8mb4\n' > /etc/mysql/conf.d/cliente.cnf
COPY nueva_base_de_datos.sql /docker-entrypoint-initdb.d/01-esquema.sql
COPY datos_iniciales.sql /docker-entrypoint-initdb.d/02-datos.sql

# Instala las versiones fijadas en poetry.lock.
FROM python:3.13-slim-bookworm AS dependencias
WORKDIR /app
RUN pip install --no-cache-dir poetry==2.4.3
ENV POETRY_VIRTUALENVS_IN_PROJECT=true
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main,despliegue --no-root --no-interaction --no-ansi

FROM python:3.13-slim-bookworm AS aplicacion
# Bibliotecas del sistema que necesita OpenCV.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home sistema
WORKDIR /app/Sistema_Academico
COPY --from=dependencias /app/.venv /app/.venv
COPY Sistema_Academico ./
RUN mkdir datos_privados && chown sistema:sistema datos_privados
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER sistema
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=6 \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/salud', timeout=4)"]
# Un solo proceso: el límite de intentos de ingreso se guarda en memoria.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "8", "--timeout", "120", "wsgi:app"]
