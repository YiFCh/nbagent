FROM python:3.12-slim
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN --mount=type=secret,id=ca,target=/etc/ssl/certs/ca-certificates.crt pip install --no-cache-dir uv==0.13.9 && UV_SYSTEM_CERTS=true uv sync --locked --no-dev
COPY scout scout
RUN chmod -R a+rX scout
ENV PATH="/srv/.venv/bin:$PATH"
USER 10001
CMD ["uvicorn","scout.api:app","--host","0.0.0.0","--port","3000"]
