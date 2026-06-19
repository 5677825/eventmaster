# two stage build
# first stage installs deps then second stage copies only what it needs

# stage 1
FROM python:3.12-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN python -m venv /opt/venv && \
    . /opt/venv/bin/activate && \
    pip install --no-cache-dir -r requirements.txt

# stage 2
FROM python:3.12-slim
ENV PATH="/opt/venv/bin:$PATH" \
    FLASK_APP=app \
    PYTHONUNBUFFERED=1
COPY --from=builder /opt/venv /opt/venv

# run as non-root
RUN useradd --create-home appuser
WORKDIR /app
COPY app ./app
COPY wsgi.py entrypoint.sh ./
RUN mkdir -p /app/instance && chmod +x entrypoint.sh && chown -R appuser:appuser /app
USER appuser

EXPOSE 5000
# gunicorn serves the app in production
ENTRYPOINT ["./entrypoint.sh"]
