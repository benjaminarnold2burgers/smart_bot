# Stage 1: Build and Install Dependencies
FROM python:3.12-bookworm as builder

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgl1-mesa-glx \
    libgl1-mesa-dri \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir=/app/wheels -r requirements.txt


# Stage 2: Final Image
FROM python:3.12-slim-bookworm

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install python packages
COPY --from=builder /app/wheels /wheels
RUN pip install --no-cache /wheels/*

# Copy source code
COPY src ./src
COPY web ./web

# Create data directories
RUN mkdir -p models logs data

# Expose ports
EXPOSE 5002

# Default command
CMD ["python", "web/monitor_app.py"]
