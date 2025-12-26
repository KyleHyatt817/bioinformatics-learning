# Execution Guide

## Host verification
```bash
nvidia-smi
```

```bash
docker run --rm --gpus all nvidia/cuda:12.2.0-runtime-ubuntu22.04 nvidia-smi
```

## Docker Compose build and run
```bash
docker compose build
```

```bash
docker compose run --rm pipeline
```

## Pytest execution
```bash
docker compose run --rm pipeline pytest -q
```

## Stub end-to-end run
```bash
docker compose run --rm pipeline python -m src.pipeline_orchestrator mode=stub
```

## GPU-enabled run validation
```bash
docker compose run --rm pipeline python -m src.pipeline_orchestrator mode=real dry_run=true
```

## Hydra override examples
```bash
docker compose run --rm pipeline python -m src.pipeline_orchestrator mode=stub resources.max_gpu_temp_c=75
```

```bash
docker compose run --rm pipeline python -m src.pipeline_orchestrator simulation.timestep_fs=1
```

## Troubleshooting
If `python3.10` is missing on the host, this is expected; run all commands via Docker Compose.
