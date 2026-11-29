FROM python:3.15-slim-trixie

# Install uv
COPY --from=ghcr.io/astral-sh/uv:0.13.6 /uv /uvx /bin/

WORKDIR /app

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies
RUN uv sync --frozen --no-install-project

# Copy application
COPY . .

# Install project
RUN uv sync --frozen

# Application listens on this internal port
EXPOSE 5001

# Start application
CMD ["uv", "run", "counter-os"]
