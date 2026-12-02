"""ORGBRO X3 via a local Bluetooth adapter or an explicit SSH print host."""

from __future__ import annotations

import re
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from fernprint_printer_drivers.base import PrinterDriver, PrintOutcome

X3_PRINTER_ID = "orgbro:x3"
# Full 864-dot head. The upstream tool's default window is 500 dots at x=320,
# which leaves the left of this roll blank and prints the label on the right.
X3_RASTER_DOTS = 864
# The tool's default feed (200) leaves a long blank after every label.
# A short push lets the cut line clear the head.
X3_FEED_STEPS = 24
# The printer drops the tail of a label if the Bluetooth link closes as soon
# as the bytes are accepted. Hold the link so the last lines, including the
# caption, actually leave the head.
X3_FINISH_SECONDS = 4
# x3print sets an 0.8s socket timeout after connect. A long label blocks on
# flow control longer than that, the send raises "timed out", and the caption
# at the bottom is never transmitted.
X3_SEND_TIMEOUT_SECONDS = 120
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
    proc = subprocess.run(argv, capture_output=True, text=True, timeout=180, check=False)
    return CmdResult(proc.returncode, proc.stdout or "", proc.stderr or "")


class OrgbroX3Driver(PrinterDriver):
    driver_id = "orgbro-x3"

    def __init__(
        self,
        *,
        ssh_target: str = "",
        mac: str,
        remote_dir: str = "~/ThermalPrinterX3",
        identity: str | None = None,
        transport: str = "ssh",
        adapter: str = "",
        script_path: str = "/opt/thermal-printer-x3/x3print.py",
        runner=None,
    ) -> None:
        self.ssh_target = ssh_target
        self.mac = mac.upper()
        self.remote_dir = remote_dir
        self.identity = identity or None
        self.transport = transport
        self.adapter = adapter.upper()
        self.script_path = Path(script_path)
        self.runner = runner or _run

    def discover(self) -> list[str]:
        local = (
            self.transport == "local"
            and _MAC.fullmatch(self.adapter)
            and self.script_path.is_file()
        )
        remote = self.transport == "ssh" and self.ssh_target
        if (local or remote) and _MAC.fullmatch(self.mac):
            return [X3_PRINTER_ID]
        return []

    def print_raster(self, printer_id: str, raster_path: Path, copies: int = 1) -> PrintOutcome:
        if printer_id != X3_PRINTER_ID:
            return PrintOutcome(False, message=f"unknown printer {printer_id}")
        if not _MAC.fullmatch(self.mac):
            return PrintOutcome(False, message="X3 MAC is not configured")
        if self.transport not in ("local", "ssh"):
            return PrintOutcome(False, message=f"unknown X3 transport {self.transport}")
        if self.transport == "local" and not _MAC.fullmatch(self.adapter):
            return PrintOutcome(False, message="X3 Bluetooth adapter MAC is not configured")
        if self.transport == "local" and not self.script_path.is_file():
            return PrintOutcome(False, message=f"missing X3 tool {self.script_path}")
        if self.transport == "ssh" and not self.ssh_target:
            return PrintOutcome(False, message="X3 SSH target is not configured")
        if not raster_path.is_file():
            return PrintOutcome(False, message=f"missing raster {raster_path}")

        remote = f"/tmp/fernprint-{raster_path.name}"
        sent = 0
        last_err = ""
        for _ in range(max(1, copies)):
            if self.transport == "local":
                command = [
                    sys.executable,
                    "-c",
                    self._finish_script(
                        str(raster_path.resolve()),
                        script_path=str(self.script_path.resolve()),
                    ),
                ]
            else:
                scp = self._ssh_base("scp") + [str(raster_path), f"{self.ssh_target}:{remote}"]
                copied = self.runner(scp)
                if copied.returncode != 0:
                    last_err = (copied.stderr or copied.stdout or "scp failed").strip()
                    break
                remote_cmd = (
                    f"cd {_shell_dir(self.remote_dir)} && python3 -c "
                    f"{shlex.quote(self._finish_script(remote))}"
                )
                command = self._ssh_base("ssh") + [self.ssh_target, remote_cmd]
            printed = self.runner(command)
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

    def _finish_script(self, remote_png: str, *, script_path: str = "x3print.py") -> str:
        argv = [
            "x3print.py",
            "image",
            remote_png,
            "--mac",
            self.mac,
            "--dots",
            str(X3_RASTER_DOTS),
            "--width",
            str(X3_RASTER_DOTS),
            "--left",
            "0",
            "--no-dither",
            "--feed",
            str(X3_FEED_STEPS),
        ]
        binding = ""
        if self.transport == "local":
            binding = (
                "_socket = mod.socket.socket\n"
                "def socket_for_adapter(*args, **kwargs):\n"
                "    sock = _socket(*args, **kwargs)\n"
                "    if sock.family == mod.socket.AF_BLUETOOTH and sock.proto == mod.socket.BTPROTO_RFCOMM:\n"
                f"        sock.bind(({self.adapter!r}, 0))\n"
                "    return sock\n"
                "mod.socket.socket = socket_for_adapter\n"
            )
        return (
            "import importlib.util, time\n"
            f"spec = importlib.util.spec_from_file_location('x3print', {script_path!r})\n"
            "mod = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(mod)\n" + binding + "_connect = mod.X3Printer.connect\n"
            "def connect(self, *args, **kwargs):\n"
            "    printer = _connect(self, *args, **kwargs)\n"
            "    if printer.sock is not None:\n"
            f"        printer.sock.settimeout({X3_SEND_TIMEOUT_SECONDS})\n"
            "    return printer\n"
            "mod.X3Printer.connect = connect\n"
            "_close = mod.X3Printer.close\n"
            "def close(self):\n"
            f"    time.sleep({X3_FINISH_SECONDS})\n"
            "    return _close(self)\n"
            "mod.X3Printer.close = close\n"
            f"mod.sys.argv = {argv!r}\n"
            "mod.main()\n"
        )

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
