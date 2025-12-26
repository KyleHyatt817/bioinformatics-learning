"""Pipeline orchestrator for FAP-TDS benchmark runs."""

from __future__ import annotations

import json
import logging
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List

import hydra
from omegaconf import OmegaConf

from src.interfaces import GenerationOutput, GenerativeModel
from src.models.config import AppConfig
from src.simulation.gamd_runner import GaMDRunner
from src.validation.openstructure_filter import OpenStructureFilter


@dataclass
class DockingResult:
    """Docking results for positive and negative selection targets."""

    fap_delta_g: float
    dpp4_delta_g: float


class StubGeometricModel(GenerativeModel):
    """Stub adapter for RFdiffusion3 + LigandMPNN pipeline."""

    def generate(self, target_name: str) -> GenerationOutput:
        sequences = ["ACDEFGHIKLMNPQRSTVWY"]
        structures = [{"backbone": [[0.0, 0.0, 0.0] for _ in range(20)]}]
        assert len(sequences) == len(structures)
        return GenerationOutput(sequences=sequences, structures=structures)

    def mode(self) -> str:
        return "stub"


class StubSequenceModel(GenerativeModel):
    """Stub adapter for MAGE + ESMFold pipeline."""

    def generate(self, target_name: str) -> GenerationOutput:
        sequences = ["WYVTSRQPMLKIHGFEDCAN"]
        structures = [{"backbone": [[1.0, 1.0, 1.0] for _ in range(20)]}]
        assert len(sequences) == len(structures)
        return GenerationOutput(sequences=sequences, structures=structures)

    def mode(self) -> str:
        return "stub"


class ThermalGuard:
    """Thermal guardrails based on GPU telemetry."""

    def __init__(self, max_temp_c: int, max_power_w: int, poll_s: int, backoff_s: int):
        self._max_temp_c = max_temp_c
        self._max_power_w = max_power_w
        self._poll_s = poll_s
        self._backoff_s = backoff_s

    def _nvml_module(self):
        import importlib.util

        if importlib.util.find_spec("pynvml") is None:
            return None
        import pynvml

        return pynvml

    def enforce(self) -> None:
        """Check GPU limits and sleep when exceeding thresholds."""

        nvml = self._nvml_module()
        if nvml is None:
            logging.warning("pynvml not installed; thermal guardrails disabled.")
            return

        nvml.nvmlInit()
        device_count = nvml.nvmlDeviceGetCount()
        for idx in range(device_count):
            handle = nvml.nvmlDeviceGetHandleByIndex(idx)
            temp = nvml.nvmlDeviceGetTemperature(handle, nvml.NVML_TEMPERATURE_GPU)
            power = nvml.nvmlDeviceGetPowerUsage(handle) / 1000.0
            if temp >= self._max_temp_c or power >= self._max_power_w:
                logging.warning(
                    "Thermal guardrail exceeded (gpu=%s temp=%s power=%s). Backing off.",
                    idx,
                    temp,
                    power,
                )
                time.sleep(self._backoff_s)
            time.sleep(self._poll_s)
        nvml.nvmlShutdown()


def _dock_stub() -> DockingResult:
    return DockingResult(fap_delta_g=-9.2, dpp4_delta_g=-5.0)


def _write_jsonl(path: Path, events: List[Dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(event) + "\n")


def _build_models(mode: str) -> Dict[str, GenerativeModel]:
    if mode == "stub":
        return {
            "geometric": StubGeometricModel(),
            "sequence": StubSequenceModel(),
        }
    raise NotImplementedError("Real adapters must be implemented for production.")


def _validate_outputs(output: GenerationOutput) -> None:
    assert output.sequences, "No sequences produced."
    assert output.structures, "No structures produced."
    assert len(output.sequences) == len(output.structures), "Shape mismatch in output."


def _filter_metrics(metrics, filtering) -> bool:
    return (
        metrics.rmsd <= filtering.max_rmsd
        and metrics.clash_score <= filtering.max_clash_score
        and metrics.ramachandran_outlier_pct <= filtering.ramachandran_outlier_pct
    )


def _filter_docking(docking: DockingResult, filtering) -> bool:
    return (
        docking.fap_delta_g <= filtering.gnina_delta_g_threshold
        and docking.dpp4_delta_g >= filtering.dpp4_delta_g_threshold
    )


@hydra.main(version_base=None, config_path="../configs", config_name="main")
def main(cfg) -> None:
    config_dict = OmegaConf.to_container(cfg, resolve=True)
    config = AppConfig.model_validate(config_dict)

    logging.basicConfig(level=getattr(logging, config.logging.level))

    run_id = datetime.utcnow().strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:8]
    output_dir = Path(config.output_dir) / run_id
    output_dir.mkdir(parents=True, exist_ok=True)

    guard = ThermalGuard(
        max_temp_c=config.resources.max_gpu_temp_c,
        max_power_w=config.resources.max_gpu_power_w,
        poll_s=config.resources.poll_interval_s,
        backoff_s=config.resources.backoff_s,
    )

    events: List[Dict] = []
    models = _build_models(config.mode)
    structure_filter = OpenStructureFilter(config.mode)
    gamd_runner = GaMDRunner(config.simulation, config.mode)

    for arm_name, model in models.items():
        guard.enforce()
        output = model.generate(config.target_name)
        _validate_outputs(output)

        if config.dry_run:
            events.append(
                {
                    "stage": "dry_run",
                    "arm": arm_name,
                    "sequences": len(output.sequences),
                    "structures": len(output.structures),
                }
            )
            continue

        metrics = structure_filter.validate(output.structures[0])
        if not _filter_metrics(metrics, config.filtering):
            events.append({"stage": "filter", "arm": arm_name, "status": "fail"})
            continue

        docking = _dock_stub() if config.mode == "stub" else _dock_stub()
        if not _filter_docking(docking, config.filtering):
            events.append({"stage": "docking", "arm": arm_name, "status": "fail"})
            continue

        system_id = f"{arm_name}_{run_id}"
        gamd_result = gamd_runner.run(system_id)
        events.append(
            {
                "stage": "gamd",
                "arm": arm_name,
                "status": "complete",
                "trajectories": gamd_result.replica_trajectories,
            }
        )

    manifest = {
        "run_id": run_id,
        "mode": config.mode,
        "dry_run": config.dry_run,
        "timestamp": datetime.utcnow().isoformat(),
        "outputs": [event for event in events],
    }
    with (output_dir / "manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)

    _write_jsonl(output_dir / "logs.jsonl", events)


if __name__ == "__main__":
    main()
