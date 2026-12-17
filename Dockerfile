# ---------- Etapa 1: construir el wheel ----------
FROM python:3.12-slim AS build

WORKDIR /build
RUN pip install --no-cache-dir build

COPY pyproject.toml README.md ./
COPY src ./src
RUN python -m build --wheel --outdir /dist


# ---------- Etapa 2: imagen final ----------
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    CRUD_DB_PATH=/data/tasks.db

# Usuario sin privilegios y carpeta para la base SQLite
RUN useradd --create-home --uid 1000 app \
    && mkdir -p /data \
    && chown app:app /data

COPY --from=build /dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl && rm -f /tmp/*.whl

USER app
WORKDIR /home/app

# La base vive aquí; monta un volumen para que sobreviva al contenedor
VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health', timeout=2)" || exit 1

# Arranca uvicorn con un solo worker (SQLite admite un solo escritor)
CMD ["crud-api"]
