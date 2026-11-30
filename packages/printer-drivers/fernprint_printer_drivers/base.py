from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PrintOutcome:
    success: bool
    output_path: Path | None = None
    message: str = ""


class PrinterDriver(ABC):
    driver_id: str

    @abstractmethod
    def discover(self) -> list[str]:
        """Return printer identifiers this driver can handle."""

    @abstractmethod
    def print_raster(self, printer_id: str, raster_path: Path, copies: int = 1) -> PrintOutcome:
        """Send a mono PNG to the printer."""