# =========================
# Base Image
# =========================
FROM python:3.11-slim

# Avoid interactive prompts
ENV DEBIAN_FRONTEND=noninteractive

# =========================
# Install system deps
# =========================
RUN apt-get update && apt-get install -y \
    git \
    build-essential \
    bash \
    && rm -rf /var/lib/apt/lists/*

# =========================
# Install Python packages
# =========================
RUN pip install --no-cache-dir pytest pytest-json-report openai python-dotenv

# =========================
# Create workspace
# =========================
WORKDIR /workspace

# =========================
# Copy orchestrator files
# =========================
COPY docker_executor.py .
COPY stage_0_data_collection.py .
COPY agent_1_failure_intelligence.py .
COPY agent_2_repair_generation.py .
COPY .env .

# Create runtime folders
RUN mkdir -p /workspace/repo
RUN mkdir -p /workspace/run_state

# =========================
# Default command
# =========================
CMD ["python", "docker_executor.py"]
