FROM python:3.13-slim AS runtime-build

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements-runtime.txt .
RUN python -m pip install --no-cache-dir \
    --target=/app/site-packages \
    --requirement requirements-runtime.txt

COPY app ./app
COPY migrations ./migrations
COPY reports ./reports
COPY worker.py ./worker.py
RUN mkdir -p /app/storage/datasets /app/storage/models && chown -R 65532:65532 /app/storage

FROM gcr.io/distroless/python3-debian13:nonroot

WORKDIR /app
COPY --from=runtime-build /app/site-packages /app/site-packages
COPY --from=runtime-build /app/app /app/app
COPY --from=runtime-build /app/migrations /app/migrations
COPY --from=runtime-build /app/reports /app/reports
COPY --from=runtime-build /app/worker.py /app/worker.py
COPY --from=runtime-build --chown=65532:65532 /app/storage /app/storage

ENV PYTHONPATH=/app/site-packages \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

EXPOSE 8000

ENTRYPOINT ["/usr/bin/python3"]
CMD ["-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

