"""GaMD simulation runner supporting stub and real execution modes."""

from __future__ import annotations

from typing import Dict

from pydantic import BaseModel, Field

from src.models.config import SimulationConfig


class GaMDResult(BaseModel):
    """Summary of GaMD outputs used for benchmark scoring."""

    replica_trajectories: Dict[str, str] = Field(
        ..., description="Mapping of replica identifiers to trajectory paths."
    )
    total_time_ns: int = Field(..., description="Total time per replica (ns).")


class GaMDRunner:
    """Molecular dynamics wrapper for Gaussian accelerated MD.

    The runner enforces fixed 100 ns per replica with two replicas to satisfy
    benchmark reproducibility constraints.
    """

    def __init__(self, config: SimulationConfig, mode: str) -> None:
        self._config = config
        self._mode = mode

    def run(self, system_id: str) -> GaMDResult:
        """Execute GaMD or return synthetic outputs in stub mode.

        Args:
            system_id: Identifier for the molecular system to simulate.

        Returns:
            GaMDResult containing paths to trajectories.
        """

        if self._config.total_time_ns != 100 or self._config.replicas != 2:
            raise AssertionError("GaMD protocol must be 100 ns with 2 replicas.")

        if self._mode == "stub":
            trajectories = {
                f"replica_{idx}": f"outputs/{system_id}/traj_replica_{idx}.xtc"
                for idx in range(1, self._config.replicas + 1)
            }
            return GaMDResult(
                replica_trajectories=trajectories,
                total_time_ns=self._config.total_time_ns,
            )

        raise NotImplementedError(
            "Real GaMD execution must be implemented for production runs."
        )
