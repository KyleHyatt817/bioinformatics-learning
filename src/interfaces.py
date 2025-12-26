"""Interfaces for model adapters and pipeline components."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List

from pydantic import BaseModel, Field


class GenerationOutput(BaseModel):
    """Container for generated sequences and structures.

    The intent is to standardize outputs from generative arms so downstream
    filters and simulations can be benchmarked consistently.
    """

    sequences: List[str] = Field(..., description="Generated amino-acid sequences.")
    structures: List[dict] = Field(
        ..., description="Backbone or full-atom structures encoded as dictionaries."
    )


class GenerativeModel(ABC):
    """Abstract base class for generative model adapters.

    All structure-first and sequence-first adapters must implement this
    interface to ensure reproducibility across benchmark arms.
    """

    @abstractmethod
    def generate(self, target_name: str) -> GenerationOutput:
        """Generate candidate sequences and structures for a given target.

        Args:
            target_name: Identifier for the biological target.

        Returns:
            GenerationOutput with sequences and structures of equal length.
        """

    @abstractmethod
    def mode(self) -> str:
        """Return adapter mode, either ""stub"" or ""real""."""
