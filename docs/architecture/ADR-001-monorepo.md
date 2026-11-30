# ADR-001 — FernPrint monorepo on devlab

## Status

Accepted — 2026-11-29

## Context

FernPrint is a greenfield app (spec §19), separate from `home-lab`. The MVP vertical slice
must ship quickly with shared rendering code for API and future edge workers.

## Decision

- uv workspace at repo root with `apps/*`, `packages/*`, `edge/*`.
- **Prototype deploy target: devlab-01 only** (`devlab-01.1fern.com`, LAN `10.1.1.227`) until
  validation completes. See [DEPLOY.md](DEPLOY.md).
- SQLite + local artifact dirs on devlab paths; no cluster dependencies in slice.

## Consequences

- Homelab ingress and apps-01 patterns are documented but not wired in code.
- Edge package remains a skeleton until M2.