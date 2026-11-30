# Hardware — ORGBRO X3 (M0 / M2)

MVP uses the **virtual printer** on devlab-01 only. Physical Bluetooth printing is out of
scope for the vertical slice.

## Vendor pin (placeholder)

Record pinned ThermalPrinterX3 git SHA in `vendor-pin.txt` before M2 vendoring.

## M0 gate checklist

- [ ] Pair X3 from dedicated BT host (not devlab VM)
- [ ] Document MAC and PIN
- [ ] `x3print.py` test label
- [ ] Measure printable width vs 80 mm hypothesis (ADR-003)