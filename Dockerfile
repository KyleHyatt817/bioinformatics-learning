# syntax=docker/dockerfile:1
FROM nvidia/cuda:12.2.0-runtime-ubuntu22.04 AS base

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        python3.10 \
        python3.10-venv \
        python3-pip \
        git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

FROM base AS runtime
COPY requirements.txt /app/requirements.txt
RUN python3.10 -m pip install --upgrade pip \
    && python3.10 -m pip install --no-cache-dir -r /app/requirements.txt

COPY src /app/src
COPY configs /app/configs
COPY scripts /app/scripts
COPY docs /app/docs
COPY tests /app/tests
COPY Makefile /app/Makefile

ENV PYTHONPATH=/app
CMD ["python3.10", "-m", "src.pipeline_orchestrator"]
