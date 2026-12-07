FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
WORKDIR /app
ARG DETECTOR_CONFIG=detector.json
COPY --chown=10001:10001 api.py detector.py ./
COPY --chown=10001:10001 ${DETECTOR_CONFIG} ./detector.json
USER 10001:10001
EXPOSE 8000
STOPSIGNAL SIGINT
CMD ["python", "-B", "api.py", "--host", "0.0.0.0", "--port", "8000"]
