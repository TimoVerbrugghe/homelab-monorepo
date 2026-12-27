FROM ghcr.io/l337-org/docker-mcp-server:2.3.1-no-scout

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

COPY server.py /opt/homelab-docker-mcp/server.py
ENTRYPOINT ["/app/.venv/bin/python", "/opt/homelab-docker-mcp/server.py"]
