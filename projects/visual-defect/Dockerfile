FROM python:3.13-slim
WORKDIR /app
COPY --chown=10001:10001 api.py detector.py detector.json ./
USER 10001:10001
EXPOSE 8000
STOPSIGNAL SIGINT
CMD ["python", "-B", "api.py", "--host", "0.0.0.0", "--port", "8000"]
