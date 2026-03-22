FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy project metadata first for better build caching
COPY pyproject.toml .

# Copy application
COPY src/ src/
COPY backend/ backend/
COPY alembic.ini ./
COPY alembic/ alembic/

# Install the application + dependencies from pyproject
RUN pip install --no-cache-dir .

# Run
EXPOSE 8080
CMD ["uvicorn", "jiraflow.api.app:app", "--host", "0.0.0.0", "--port", "8080"]
