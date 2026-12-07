FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY alembic.ini .
COPY alembic ./alembic
COPY docker-entrypoint.sh .
RUN chmod +x docker-entrypoint.sh \
    && useradd --create-home --uid 10001 --shell /usr/sbin/nologin muse \
    && mkdir -p /app/storage \
    && chown -R muse:muse /app

USER muse

EXPOSE 8000

CMD ["./docker-entrypoint.sh"]
