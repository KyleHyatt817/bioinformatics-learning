"""Pydantic configuration models for the FAP-TDS benchmark pipeline."""

from __future__ import annotations

from typing import List, Literal

from pydantic import BaseModel, Field, PositiveInt


class ResourceConfig(BaseModel):
    """Thermal and power guardrails for GPU resources."""

    max_gpu_temp_c: PositiveInt = Field(
        ..., description="Maximum allowed GPU temperature in Celsius."
    )
    max_gpu_power_w: PositiveInt = Field(
        ..., description="Maximum allowed GPU power draw in Watts."
    )
    poll_interval_s: PositiveInt = Field(
        5, description="Polling interval for GPU telemetry."
    )
    backoff_s: PositiveInt = Field(
        30, description="Backoff time when guardrails are exceeded."
    )


class SimulationConfig(BaseModel):
    """GaMD simulation parameters for reproducible dynamics."""

    total_time_ns: PositiveInt = Field(
        100, description="Total GaMD time per replica in nanoseconds."
    )
    replicas: PositiveInt = Field(2, description="Number of replicas per system.")
    ph_conditions: List[float] = Field(
        default_factory=lambda: [6.5, 7.4],
        description="pH conditions for replicated simulations.",
    )
    timestep_fs: PositiveInt = Field(2, description="Integration timestep in fs.")


class FilteringConfig(BaseModel):
    """Cutoffs and metrics for structure validation and docking."""

    max_rmsd: float = Field(..., description="Maximum RMSD in angstroms.")
    max_clash_score: float = Field(..., description="Maximum clash score allowed.")
    ramachandran_outlier_pct: float = Field(
        ..., description="Maximum percent of Ramachandran outliers."
    )
    gnina_delta_g_threshold: float = Field(
        ..., description="Docking ΔG threshold for positive selection."
    )
    dpp4_delta_g_threshold: float = Field(
        ..., description="Docking ΔG threshold for negative selection."
    )


class LoggingConfig(BaseModel):
    """Logging configuration to ensure traceability."""

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(
        "INFO", description="Logging verbosity level."
    )


class AppConfig(BaseModel):
    """Root configuration for the benchmark pipeline."""

    mode: Literal["stub", "real"] = Field(
        "stub", description="Adapter mode for heavy compute modules."
    )
    dry_run: bool = Field(
        False, description="Validate wiring and shapes without heavy compute."
    )
    output_dir: str = Field("outputs", description="Base directory for outputs.")
    target_name: str = Field("FAP", description="Target protein identifier.")
    resources: ResourceConfig
    simulation: SimulationConfig
    filtering: FilteringConfig
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
