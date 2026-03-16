FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

# Create non-root user early
RUN useradd -m -u 1000 bedrock_agentcore

WORKDIR /app

EXPOSE 9000
EXPOSE 8000
EXPOSE 8080

ENV UV_SYSTEM_PYTHON=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_NO_PROGRESS=1 \
    PYTHONUNBUFFERED=1 \
    DOCKER_CONTAINER=1 \
    AWS_REGION=us-east-1 \
    AWS_DEFAULT_REGION=us-east-1


ENTRYPOINT [ "opentelemetry-instrument", "python"]
CMD ["-m", "mcp_server"]

# Install dependencies as root, then switch user
COPY requirements.txt .
RUN uv pip install -r requirements.txt
RUN uv pip install aws-opentelemetry-distro==0.12.2

# Switch to non-root user before copying code
USER bedrock_agentcore

# Copy code last for better layer caching
COPY --chown=bedrock_agentcore:bedrock_agentcore . .
