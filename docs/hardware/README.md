# Hardware — ORGBRO X3 (M0 / M2)

## Current connection — devlab USB dongle, December 1, 2026

The ORGBRO X3 now prints **directly from devlab-01**, replacing the Lyre SSH
bridge. The user confirmed the first test label printed. Its clipped `Active`
text exposed an existing template-width bug, corrected in
`notebook.project-header` version **1.0.1**; its title/rule, status and QR now
stay inside the 864-dot media profile. A corrected test was sent afterward.

| Item | Verified value |
| --- | --- |
| USB Bluetooth controller | `58:D8:12:72:DE:39`, currently `hci1`, USB `3625:010b` |
| Built-in controller | `60:DD:8E:75:2E:E2`; not selected for X3 jobs |
| Printer | `05:04:00:00:CF:D6`, name `X3`, RFCOMM channel 1 |
| Studio | `http://devlab-01.1fern.com:8050/` |
| Printer choice | **ORGBRO X3 (devlab-01)**, stable ID `orgbro:x3` |
| Driver | `FERNPRINT_X3_TRANSPORT=local`; socket bound to the USB controller MAC |
| Runtime | Docker host network namespace, non-privileged, no Lyre key mount |
| Bluetooth service | Enabled and active on devlab |
| Protocol probe | Firmware (`0x11`) and status (`0x10`) replies received from the container |

The adapter is selected by MAC rather than `hci1`, since Linux can assign a
different index after reboot. A missing adapter/tool fails the job; local mode
does not fall back to Lyre or the built-in radio. This X3 can communicate
without a persistent Bluetooth bond, as in the earlier Lyre sessions.

Docker includes `x3print.py` and its license from upstream commit
`38c1bf2e4351681818408ea974a49e0a89b55313`, with SHA-256 checks in the
Dockerfile. The existing **864-dot width, 24 feed steps, 120-second send timeout
and four-second connection hold** remain in use.

Relevant configuration is in `compose.yaml`. SSH transport remains available
only when explicitly configured with `FERNPRINT_X3_TRANSPORT=ssh` and an SSH
target, remote directory and identity mount. The sections below are historical
discovery and Lyre setup records; they do not describe the active print path.

## Historical printer location and discovery

The ORGBRO X3 was previously at **Lyre**, on the living-room side table
(`10.1.1.x` Wi‑Fi, UniFi client `lyre`). During those earlier sessions it was
not next to devlab-01.

## Studio vs edge (deployment split)

| Role | Host | Rationale |
|------|------|-----------|
| **FernPrint API / Studio** | **devlab-01** | Greenfield repo, Compose on `:8050`, virtual driver, design/render/jobs |
| **fernprint-edge + BlueZ** | **Lyre (preferred)** | Co-located with the printer; onboard Pi 4 Bluetooth; Python 3.13; stable SSH from devlab |
| **Alternate edge** | **n150** or basement **sentinel** | Use if Lyre BT is unsuitable, pairing conflicts with kiosk/audio, or edge needs more CPU/disk |

### Edge host decision tree

1. Is the printer within ~3 m of **Lyre**? → **Yes** (living room).
2. Can Lyre run BlueZ classic BT (SPP/RFCOMM) without breaking house-display kiosk?
   → **Yes** on current OS (Raspberry Pi OS, BlueZ 5.82); adapter was off by default,
   power-on is reversible.
3. Does `bluetoothctl scan` show a device named **`X3`** while the printer flashes green?
   → If **yes**, pair on **Lyre** and run M0/`x3print.py` there; point M2 edge worker at Lyre.
4. If **no** after retries (phone still bonded, dead battery, wrong mode): try a **dedicated**
   Bluetooth host in the same room (small Pi/USB dongle) or temporarily pair from a laptop
   at Lyre, then document MAC for Lyre `connect`.
5. **Do not** rely on devlab-01’s Intel AX201 radio for M0 acceptance — devlab is remote
   from the hardware.

## Vendor reference

Upstream driver: [ThermalPrinterX3](https://github.com/Nr44suessauer/ThermalPrinterX3)
(Snap & Tag / ORGBRO X3, YK/YZW protocol, classic Bluetooth SPP/RFCOMM, PIN usually
`0000`). Pinned SHA: see `vendor-pin.txt`.

## M0 discovery procedure (devlab or edge host)

Prerequisites: printer **on**, green light **flashing** (discoverable/pairing mode),
within ~3 m of the machine’s Bluetooth radio.

1. **Adapter check**

   ```bash
   rfkill list
   bluetoothctl show
   hciconfig -a    # optional
   bluetoothctl list
   ```

   Adapter must be powered, not soft/hard blocked (`rfkill`).

2. **Scan** (advertised name is typically `X3`)

   ```bash
   bluetoothctl power on
   bluetoothctl pairable on
   bluetoothctl --timeout 30 scan on
   # wait until [NEW] Device … X3 appears
   bluetoothctl devices
   ```

   Or use upstream helper after cloning ThermalPrinterX3:

   ```bash
   bluetoothctl scan on   # read MAC for device named X3
   ./scripts/pair.sh AA:BB:CC:DD:EE:FF
   python3 x3print.py status
   ```

3. **Pair / trust / connect** (if `X3` seen)

   ```bash
   bluetoothctl agent on
   bluetoothctl pair <MAC>      # PIN 0000 if prompted
   bluetoothctl trust <MAC>
   bluetoothctl connect <MAC>
   ```

4. **Connectivity only** (not hardware acceptance): `python3 x3print.py status` or
   `x3print.py text 'test'` — **acceptance** requires a verified physical label, not
   just RFCOMM connect.

## devlab-01 session — 2026-11-30 (M0 urgent)

| Item | Result |
|------|--------|
| Bluetooth adapter | **Yes** — Intel AX201 USB (`hci0`), controller `60:DD:8E:75:2E:E2`, HCI 5.2, powered |
| `rfkill` / soft block | Not blocked |
| BlueZ on host | Was missing; `bluez` + `rfkill` installed for this session |
| Scan (~30–40 s × 2 + x3print scan 30 s) | **No device named `X3` / ORGBRO / Snap&Tag** |
| Nearby devices seen | ~18–24 BLE/BT peripherals (e.g. Fosi Audio, Fire TV, various random IDs) — none matched printer |
| `x3print.detect_mac()` | `''` (empty) |
| Pair / trust / connect | **Not attempted** — no candidate MAC |
| ORGBRO X3 MAC | **Unknown** |
| Firmware | **Not queried** (no connection) |

### Lyre session — 2026-11-30 (operator present, discoverable mode)

| Item | Result |
|------|--------|
| FernPrint API `:8050` | **ok** — `GET /api/v1/health` → `{"status":"ok"}`; artifact `805f6bec-f611-42bb-8b31-34ebe9265fc9` preview 200 |
| Compose | `fernprint` container **healthy** on devlab |
| `~/ThermalPrinterX3` on Lyre | Present |
| BT adapter | `hci0` Cypress onboard, powered after `rfkill unblock` |
| Scans | Multiple passes while operator at printer: no name **`X3`**, ORGBRO, Snap&Tag, or YK/YZW |
| `bluetoothctl devices Paired` | Empty (no cached X3) |
| `x3print.detect_mac()` | `''` |
| Print | **Not attempted** |

**Likely blocker:** Lyre’s Bluetooth radio is inside the **house-display kiosk**; the ORGBRO may need to sit within ~30 cm of the Pi antenna during pairing, not only on the table next to the operator.

### Blockers

- Printer not visible on devlab-01’s radio during the session. Common causes: printer not
  in the same room as devlab-01, pairing window timed out, or phone/app still bonded (only
  one central at a time).
- Repo note: edge worker is intended for a **dedicated Bluetooth host** next to the
  printer. The ORGBRO X3 is kept in the **living room (Lyre area)** — not at devlab.

## Architecture (prototype)

| Role | Host |
|------|------|
| Studio + API + virtual printer | **devlab-01** (`10.1.1.227`, Compose **:8050**) |
| Physical printer + Bluetooth edge (M0/M2) | **Lyre** living room (`lyre.1fern.com` → `10.1.1.177`) |

## Lyre edge host — M0 sessions (living room)

Printer is co-located with Lyre. SSH from devlab: `ssh living-room` (`lyre@10.1.1.177`,
key `~/.ssh/living-room`). OS: Raspberry Pi OS `6.18.60+rpt-rpi-v8`, Python **3.13.5**,
**house-display** kiosk active. Onboard BT: `hci0` `D8:3A:DD:4C:E6:1A`, BlueZ **5.82**
(default **off** / rfkill-blocked until `sudo rfkill unblock bluetooth`).

| Session | Scan | Pair |
|---------|------|------|
| 2026-11-29 / 30 | No **`X3`** / ORGBRO / Snap&Tag | Not attempted; MAC **unknown** |
| 2026-11-30 ~02:36 UTC (operator at Lyre, green flash claimed) | **Fail** — 60s + 75s `scan on`, 65s `scan bredr`, 75s `x3print` list, `hcitool inq` (classic: Fire TV + Fosi only on longer passes) | Not attempted; MAC **unknown** |

**Kiosk caveat:** edge worker on Lyre must stay lightweight and must not disturb
house-display (M2).

### Operator — when X3 is flashing green

Unpair from phone/app first, then from devlab:

```bash
ssh living-room 'sudo rfkill unblock bluetooth; sudo bluetoothctl power on; bluetoothctl pairable on; bluetoothctl --timeout 45 scan on'
ssh living-room 'bluetoothctl devices | grep -i x3'
ssh living-room 'bluetoothctl agent on; bluetoothctl pair <MAC>; bluetoothctl trust <MAC>; bluetoothctl connect <MAC>'
```

PIN is not required for this unit (`LegacyPairing: no`). Recorded MAC:

**`05:04:00:00:CF:D6`** (name `X3`, icon printer, RFCOMM channel 1).

Bonding does not stick (`pair` reports success, then `Paired: no`). Printing still
works while the LED is **solid green**:

```bash
ssh living-room 'cd ~/ThermalPrinterX3 && python3 x3print.py status --mac 05:04:00:00:CF:D6'
X3_MAC=05:04:00:00:CF:D6 ./scripts/lyre-print-artifact.sh 805f6bec-f611-42bb-8b31-34ebe9265fc9
```

### Next steps (operator)

1. Pair at Lyre (not devlab) with line-of-sight to the printer.
2. Re-scan until `bluetoothctl devices` lists **`X3`**.
3. `x3print.py status` and a test print; record firmware and width (ADR-003).
4. Update this file with MAC and outcome.

## E2E round-trip — 2026-11-30 (devlab + Lyre)

| Tier | Result |
|------|--------|
| API → render → virtual **CONFIRMED** | **Pass** — jobs `57a3b4e1-…`, `b8099b5f-…`; notebook artifact `805f6bec-f611-42bb-8b31-34ebe9265fc9` (864×472 1-bit) |
| Lyre scan for **X3** | **Fail** — no MAC; `x3print.detect_mac()` `''`; `x3print.py status` not run (no MAC) |
| Physical print | **Sent 2026-11-30** — `x3print.py image` of artifact `805f6bec-…` to `05:04:00:00:CF:D6`: “Print job sent (content 500x273 px inside the 864-dot raster).” Paper output is operator-confirmed only. |

Silver path after pairing:

```bash
./scripts/lyre-print-artifact.sh 805f6bec-f611-42bb-8b31-34ebe9265fc9
```

Gold path (queued edge worker) remains M2.

### M0 scan failure — flashing green, never phone-paired (2026-11-30)

Despite user-confirmed **green flash** and **no prior pairing**, Lyre scans (60–75s,
BR/EDR attempts, `hcitool inq`, `x3print` scan) did **not** list a device named
**`X3`**. Likely causes:

| Cause | Mitigation |
|-------|------------|
| Green **flash** is charging, not pairing | On the related X1 manual, **slow green flash = charging while off**. **Solid green = on / working**. Holding power did not produce a second “rapid” mode on this unit (confirmed 2026-11-30). |
| Printer still off | Short-press power until the LED is **solid green**, then scan. Prefer unplugged from USB if the LED only flashes while charging. |
| Pi antenna inside DSI case | Set printer on **Lyre case top**, &lt;30 cm |
| App-only pairing (vendor) | [X3 support](https://orgbro.com/x3-support/) says pair inside Snap&amp;Tag, not the phone Bluetooth menu. Linux still looks for a classic device named **`X3`** once the printer is **on**. |
| Wrong transport | [Open-Orgbro](https://github.com/a-gians/Open-Orgbro) is BLE; ThermalPrinterX3 is classic SPP. Match the radio the unit actually uses. |

Helper from devlab:

```bash
./scripts/pair-x3-lyre.sh
```

**Workaround for acceptance:** bring printer to **devlab-01** once (Intel AX201) to
pair and print, then store MAC and reconnect from Lyre when co-located.

## M0 gate checklist

- [x] Discover X3 from Lyre while LED is solid green — MAC `05:04:00:00:CF:D6`
- [x] Document MAC (SSP; PIN not used). Bond does not persist.
- [x] `x3print.py status` and FernPrint PNG `image` transmission succeeded
- [ ] Measure printable width vs 80 mm hypothesis (ADR-003)
