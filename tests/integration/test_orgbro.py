import sys
from pathlib import Path

from fernprint_printer_drivers.orgbro import X3_PRINTER_ID, CmdResult, OrgbroX3Driver


def test_orgbro_sends_raster(tmp_path: Path):
    raster = tmp_path / "label.png"
    raster.write_bytes(b"png")
    calls: list[list[str]] = []

    def runner(argv: list[str]) -> CmdResult:
        calls.append(argv)
        if argv[0] == "ssh":
            return CmdResult(0, "Print job sent\n", "")
        return CmdResult(0, "", "")

    driver = OrgbroX3Driver(
        ssh_target="lyre@lyre.1fern.com",
        mac="05:04:00:00:cf:d6",
        identity="/keys/living-room",
        runner=runner,
    )
    outcome = driver.print_raster(X3_PRINTER_ID, raster, copies=1)
    assert outcome.success
    assert calls[0][0] == "scp"
    assert "05:04:00:00:CF:D6" in calls[1][-1]
    assert "--mac" in calls[1][-1]
    command = calls[1][-1]
    assert "--width" in command and "864" in command
    assert "--left" in command
    assert "--no-dither" in command
    assert "--feed" in command and "24" in command
    assert "time.sleep(4)" in command
    assert "settimeout(120)" in command
    assert "$HOME/" in calls[1][-1]
    assert "'~/" not in calls[1][-1]


def test_orgbro_rejects_bad_mac(tmp_path: Path):
    raster = tmp_path / "label.png"
    raster.write_bytes(b"png")
    driver = OrgbroX3Driver(ssh_target="living-room", mac="not-a-mac", runner=lambda _a: None)
    outcome = driver.print_raster(X3_PRINTER_ID, raster)
    assert not outcome.success


def test_local_orgbro_binds_configured_adapter_without_ssh(tmp_path: Path):
    raster = tmp_path / "label.png"
    raster.write_bytes(b"png")
    tool = tmp_path / "x3print.py"
    tool.write_text("# test tool\n")
    calls = []

    def runner(argv):
        calls.append(argv)
        return CmdResult(0, "Print job sent\n", "")

    driver = OrgbroX3Driver(
        transport="local",
        adapter="58:d8:12:72:de:39",
        mac="05:04:00:00:cf:d6",
        script_path=str(tool),
        runner=runner,
    )
    assert driver.discover() == [X3_PRINTER_ID]
    assert driver.print_raster(X3_PRINTER_ID, raster, copies=2).success
    assert len(calls) == 2
    for command in calls:
        assert command[:2] == [sys.executable, "-c"]
        script = command[2]
        compile(script, "x3-local-print", "exec")
        assert "sock.bind(('58:D8:12:72:DE:39', 0))" in script
        assert str(tool) in script and str(raster) in script
        assert "settimeout(120)" in script and "time.sleep(4)" in script
        assert "--width" in script and "864" in script and "--no-dither" in script


def test_local_orgbro_requires_adapter_and_never_falls_back_to_ssh(tmp_path: Path):
    raster = tmp_path / "label.png"
    raster.write_bytes(b"png")
    calls = []
    driver = OrgbroX3Driver(
        transport="local",
        adapter="",
        ssh_target="living-room",
        mac="05:04:00:00:CF:D6",
        runner=calls.append,
    )
    assert driver.discover() == []
    outcome = driver.print_raster(X3_PRINTER_ID, raster)
    assert not outcome.success and "adapter" in outcome.message
    assert calls == []


def test_local_orgbro_requires_installed_tool(tmp_path: Path):
    raster = tmp_path / "label.png"
    raster.write_bytes(b"png")
    driver = OrgbroX3Driver(
        transport="local",
        adapter="58:D8:12:72:DE:39",
        mac="05:04:00:00:CF:D6",
        script_path=str(tmp_path / "missing.py"),
    )
    assert driver.discover() == []
    outcome = driver.print_raster(X3_PRINTER_ID, raster)
    assert not outcome.success and "missing X3 tool" in outcome.message
