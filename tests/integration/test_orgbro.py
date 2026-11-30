from pathlib import Path

from fernprint_printer_drivers.orgbro import CmdResult, OrgbroX3Driver, X3_PRINTER_ID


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
