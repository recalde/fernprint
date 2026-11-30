from __future__ import annotations

import shutil
from pathlib import Path

from fernprint_printer_drivers.base import PrintOutcome, PrinterDriver

VIRTUAL_PRINTER_ID = "virtual:default"


class VirtualPrinterDriver(PrinterDriver):
    driver_id = "virtual"

    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._written: set[str] = set()

    def discover(self) -> list[str]:
        return [VIRTUAL_PRINTER_ID]

    def print_raster(self, printer_id: str, raster_path: Path, copies: int = 1) -> PrintOutcome:
        if printer_id != VIRTUAL_PRINTER_ID:
            return PrintOutcome(False, message=f"unknown printer {printer_id}")
        if not raster_path.is_file():
            return PrintOutcome(False, message=f"missing raster {raster_path}")
        dest = self.output_dir / raster_path.name
        key = str(dest)
        if key in self._written and dest.exists():
            return PrintOutcome(True, output_path=dest, message="idempotent skip")
        for _ in range(copies):
            shutil.copy2(raster_path, dest)
        self._written.add(key)
        return PrintOutcome(True, output_path=dest, message="virtual write ok")