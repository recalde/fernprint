"""ORGBRO X3 via ThermalPrinterX3 on a Bluetooth host (Lyre)."""

from __future__ import annotations

import re
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path

from fernprint_printer_drivers.base import PrintOutcome, PrinterDriver

X3_PRINTER_ID = "orgbro:x3"
_MAC = re.compile(r"^[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}$")


def _shell_dir(path: str) -> str:
    """Quote a remote directory. A leading ~ must stay unquoted so the shell expands it."""
    if path == "~":
        return "$HOME"
    if path.startswith("~/"):
        return "$HOME/" + shlex.quote(path[2:])
    return shlex.quote(path)


@dataclass
class CmdResult:
    returncode: int
    stdout: str
    stderr: str


def _run(argv: list[str]) -> CmdResult:
    proc = subprocess.run(argv, capture_output=True, text=True, timeout=120, check=False)
    return CmdResult(proc.returncode, proc.stdout or "", proc.stderr or "")


class OrgbroX3Driver(PrinterDriver):
    driver_id = "orgbro-x3"

    def __init__(
        self,
        *,
        ssh_target: str,
        mac: str,
        remote_dir: str = "~/ThermalPrinterX3",
        identity: str | None = None,
        runner=None,
    ) -> None:
        self.ssh_target = ssh_target
        self.mac = mac.upper()
        self.remote_dir = remote_dir
        self.identity = identity or None
        self.runner = runner or _run

    def discover(self) -> list[str]:
        if self.ssh_target and _MAC.match(self.mac):
            return [X3_PRINTER_ID]
        return []

    def print_raster(self, printer_id: str, raster_path: Path, copies: int = 1) -> PrintOutcome:
        if printer_id != X3_PRINTER_ID:
            return PrintOutcome(False, message=f"unknown printer {printer_id}")
        if not _MAC.match(self.mac):
            return PrintOutcome(False, message="X3 MAC is not configured")
        if not self.ssh_target:
            return PrintOutcome(False, message="X3 SSH target is not configured")
        if not raster_path.is_file():
            return PrintOutcome(False, message=f"missing raster {raster_path}")

        remote = f"/tmp/fernprint-{raster_path.name}"
        sent = 0
        last_err = ""
        for _ in range(max(1, copies)):
            scp = self._ssh_base("scp") + [str(raster_path), f"{self.ssh_target}:{remote}"]
            copied = self.runner(scp)
            if copied.returncode != 0:
                last_err = (copied.stderr or copied.stdout or "scp failed").strip()
                break
            remote_cmd = (
                f"cd {_shell_dir(self.remote_dir)} && "
                f"python3 x3print.py image {shlex.quote(remote)} --mac {self.mac}"
            )
            printed = self.runner(self._ssh_base("ssh") + [self.ssh_target, remote_cmd])
            if printed.returncode != 0:
                last_err = (printed.stderr or printed.stdout or "x3print failed").strip()
                if sent:
                    return PrintOutcome(
                        False,
                        message=f"uncertain after {sent} copy: {last_err}",
                    )
                break
            sent += 1
        if sent == max(1, copies):
            return PrintOutcome(True, message=f"sent {sent} copy to {self.mac}")
        return PrintOutcome(False, message=last_err or "print failed")

    def _ssh_base(self, program: str) -> list[str]:
        argv = [
            program,
            "-o",
            "BatchMode=yes",
            "-o",
            "StrictHostKeyChecking=accept-new",
        ]
        if self.identity:
            argv.extend(["-i", self.identity])
        return argv
