#!/usr/bin/env bash
# Discover and pair ORGBRO X3 on Lyre (classic BT SPP). Run from devlab-01.
set -euo pipefail

LYRE="${LYRE_SSH:-living-room}"
SCAN_SEC="${SCAN_SEC:-50}"

echo "==> Enable Lyre Bluetooth (${LYRE})"
ssh "$LYRE" 'sudo rfkill unblock bluetooth 2>/dev/null || true; sudo bluetoothctl power on; bluetoothctl pairable on'

echo "==> Scan ${SCAN_SEC}s (printer ON: solid green, not the charging blink; within 30 cm of Lyre)"
ssh "$LYRE" "bluetoothctl --timeout ${SCAN_SEC} scan on" || true

echo "==> Candidates (name contains x3 / orgbro / snap / print / thermo):"
ssh "$LYRE" 'bluetoothctl devices' | grep -iE 'x3|orgbro|snap|print|thermo' || true

echo "==> All devices:"
ssh "$LYRE" 'bluetoothctl devices'

if [[ -n "${X3_MAC:-}" ]]; then
  mac="$X3_MAC"
else
  mac="$(ssh "$LYRE" 'bluetoothctl devices' | awk 'tolower($0) ~ /x3/ {print $2; exit}')"
fi

if [[ -z "$mac" ]]; then
  echo
  echo "No X3 found. Try:"
  echo "  - Solid green (printer on). Slow green blink is charging while off — not a pairing mode."
  echo "  - Printer on top of Lyre case (Pi antenna is inside the kiosk)"
  echo "  - Fresh batteries / USB power"
  echo "  - Temporary USB Bluetooth dongle on Lyre if RF is blocked"
  exit 1
fi

echo "==> Pair ${mac} (PIN 0000)"
ssh "$LYRE" "bluetoothctl agent on; bluetoothctl pair ${mac}; bluetoothctl trust ${mac}; bluetoothctl connect ${mac}"

echo "OK. Export for prints: export X3_MAC=${mac}"
echo "Test: ssh ${LYRE} 'cd ~/ThermalPrinterX3 && python3 x3print.py status'"