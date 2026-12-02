# Deployment — prototype vs production

## Prototype on devlab (MVP — current)

| Item | Value |
|------|--------|
| Host | **devlab-01** (native Ubuntu on HP ProDesk; not a Proxmox node) |
| DNS | `devlab-01.1fern.com` |
| House LAN | `10.1.1.227` |
| Operator account | `recalde` |
| Repo path | `/home/recalde/workspaces/fernprint` |
| Studio/API port | **8050**, Docker host networking |
| Data | `/home/recalde/workspaces/fernprint/data` bind-mounted to `/data` |
| Printer | Virtual driver plus **ORGBRO X3 (devlab-01)** through USB Bluetooth `58:D8:12:72:DE:39` |
| Auth | None (slice); see ADR-004 |

Since December 1, 2026, Compose uses the host network namespace for local
Bluetooth RFCOMM sockets. Uvicorn and the healthcheck use **8050** directly;
there is no Docker `ports` mapping. No privileged-container setting or SSH key
mount is needed. Printer configuration and verification are in
[`../hardware/README.md`](../hardware/README.md).

**Workflow from a remote desk:**

```bash
ssh devlab
cd /home/recalde/workspaces/fernprint
./scripts/dev-up.sh
```

Native development (no Docker) uses the same `data/` paths; see `deploy/compose/devlab.env.example`.

## Future production host (deferred)

Moving FernPrint to **apps-01** (VM 105), `platform_default` Compose, or public
`print.1fern.com` via **ingress-01** requires a **separate approved change** in the
home-lab monorepo (`packages/ingress`, catalog, Authentik). **Do not configure those
in the FernPrint prototype pass.**

Checklist before cutover (documentation only):

1. Devlab soak: gallery → editor → preview → virtual print → history stable for N days.
2. Hardware path: M2 edge worker + ORGBRO X3 calibration on a Bluetooth-capable host.
3. Ingress blueprint + OIDC (ADR-004).
4. Backup strategy for SQLite/artifacts or migration to Postgres (M3+).

## Explicit non-goals for prototype

- No apps-01 / host-01 / host-02 deployment
- No Cloudflare tunnel or `print.1fern.com` route
- No Authentik application
