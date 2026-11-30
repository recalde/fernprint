# ADR-002 — Single SVG → mono raster pipeline

## Status

Accepted

## Decision

One code path in `packages/rendering`: validate fields → layout (mm→dots) → canonical SVG
(black on white) → CairoSVG raster → Pillow 1-bit PNG. Preview and print bytes are identical
in the vertical slice.

## Rationale

Deterministic golden tests, shared preview/print artifacts, edge workers only transport PNGs.