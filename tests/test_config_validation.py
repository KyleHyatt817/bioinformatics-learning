"""Tests for configuration validation using pydantic models."""

from src.models.config import AppConfig


def test_config_validation_defaults():
    payload = {
        "mode": "stub",
        "dry_run": True,
        "output_dir": "outputs",
        "target_name": "FAP",
        "resources": {
            "max_gpu_temp_c": 80,
            "max_gpu_power_w": 200,
            "poll_interval_s": 5,
            "backoff_s": 30,
        },
        "simulation": {
            "total_time_ns": 100,
            "replicas": 2,
            "ph_conditions": [6.5, 7.4],
            "timestep_fs": 2,
        },
        "filtering": {
            "max_rmsd": 2.0,
            "max_clash_score": 5.0,
            "ramachandran_outlier_pct": 1.0,
            "gnina_delta_g_threshold": -8.0,
            "dpp4_delta_g_threshold": -6.0,
        },
        "logging": {"level": "INFO"},
    }

    config = AppConfig.model_validate(payload)
    assert config.simulation.total_time_ns == 100
    assert config.simulation.replicas == 2
