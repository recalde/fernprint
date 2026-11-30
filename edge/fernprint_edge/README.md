# fernprint-edge (skeleton)

Milestone 2: systemd worker on a host with Bluetooth that polls FernPrint for
claimed jobs, verifies checksums, and invokes the ORGBRO X3 driver. **Not wired
in the MVP vertical slice.**

Prototype API and Studio run on **devlab-01 only** until hardware edge is validated.

**Planned edge host (M0/M2):** **Lyre** (`10.1.1.151`) — printer lives in the living
room; devlab-01 scan cannot see it. Alternates: n150 or basement Pi if Lyre BT
must stay off for kiosk stability. Enable radio: `sudo rfkill unblock bluetooth`.