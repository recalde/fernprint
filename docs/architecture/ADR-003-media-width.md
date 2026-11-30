# ADR-003 — 80 mm media profile (unverified)

## Status

Accepted with hypothesis flag

## Decision

Default `MediaProfile` uses `printable_width_dots=864` at `dpi=300`, matching vendor docs,
but `verified=false` until calibration against physical ORGBRO X3 paper.

## Note

Reference ThermalPrinterX3 driver cites ~53 mm printable width; marketing may say 80 mm.
M2 calibration wizard must override profile per roll.