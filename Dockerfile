FROM node:22-bookworm AS web
WORKDIR /build
COPY apps/web/package.json apps/web/package-lock.json* ./
RUN npm install
COPY apps/web/ ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:python3.12-bookworm AS api
WORKDIR /app
# Pin the existing MIT-licensed X3 tool and its license; no host checkout dependency.
ADD --checksum=sha256:7d5ce2d03f243f13ba0b4ff2cbdae8c2aa61280377ae785614b587ca2776fc70 https://raw.githubusercontent.com/Nr44suessauer/ThermalPrinterX3/38c1bf2e4351681818408ea974a49e0a89b55313/x3print.py /opt/thermal-printer-x3/x3print.py
ADD --checksum=sha256:d8453b235e6d644b5f0599d6f8f4d631a9eada3a8970a185de21db35d2857e72 https://raw.githubusercontent.com/Nr44suessauer/ThermalPrinterX3/38c1bf2e4351681818408ea974a49e0a89b55313/LICENSE /opt/thermal-printer-x3/LICENSE
RUN apt-get update && apt-get install -y --no-install-recommends \
    libcairo2 libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0 \
    fonts-dejavu-core curl openssh-client \
  && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml ./
COPY apps/api/pyproject.toml apps/api/
COPY packages/rendering/pyproject.toml packages/rendering/
COPY packages/templates/pyproject.toml packages/templates/
COPY packages/printer-drivers/pyproject.toml packages/printer-drivers/
COPY edge/fernprint_edge/pyproject.toml edge/fernprint_edge/
COPY packages/ packages/
COPY edge/ edge/
COPY templates/ templates/
COPY examples/ examples/
RUN uv sync --package fernprint-api --no-dev
COPY apps/api/ apps/api/
COPY --from=web /build/dist apps/web/dist
ENV DATABASE_URL=sqlite+aiosqlite:////data/fernprint.db
ENV ARTIFACT_DIR=/data/artifacts
ENV FERNPRINT_VIRTUAL_DIR=/data/artifacts/virtual-print
ENV TEMPLATES_DIR=/app/templates
ENV COMPUTERS_DIR=/app/examples/computers
EXPOSE 8000
CMD ["uv", "run", "--package", "fernprint-api", "uvicorn", "fernprint_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
