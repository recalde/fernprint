# FernPrint

Declarative monochrome label studio and print job API. **MVP runs on devlab-01 only**
(`devlab-01.1fern.com`, LAN `10.1.1.227`) — not on apps-01 or Proxmox ingress until
explicitly approved after prototype validation.

## Quick start (devlab-01)

```bash
cd /home/recalde/workspaces/fernprint
uv sync
cd apps/web && npm install && npm run build && cd ../..
uv run --package fernprint-api uvicorn fernprint_api.main:app --host 0.0.0.0 --port 8000
# Studio: http://127.0.0.1:8000/  API docs: http://127.0.0.1:8000/docs
```

Docker Compose (published **8050** on devlab):

```bash
./scripts/dev-up.sh
# http://devlab-01.1fern.com:8050 or http://10.1.1.227:8050
```

Data volumes (SQLite + artifacts):

- `/home/recalde/workspaces/fernprint/data/fernprint.db`
- `/home/recalde/workspaces/fernprint/data/artifacts/`

## Workspace layout

| Path | Role |
|------|------|
| `apps/api` | FastAPI `/api/v1` |
| `apps/web` | React Studio (Vite) |
| `packages/rendering` | SVG → mono PNG pipeline |
| `packages/templates` | YAML schema + loader |
| `packages/printer-drivers` | Virtual driver (X3 in M2) |
| `templates/` | Built-in label templates |
| `edge/fernprint_edge` | M2 skeleton only |

## Tests

```bash
uv sync --group dev
uv run pytest -q
cd apps/web && npm run build
```

## Physical print (M0 silver path)

Studio and virtual jobs run on devlab. The ORGBRO X3 is at **Lyre** — pair from
`ssh living-room`, then:

```bash
./scripts/lyre-print-artifact.sh <artifact-id>
```

See [docs/hardware/README.md](docs/hardware/README.md) for Bluetooth pairing (PIN `0000`).

## Deploy scope

See [docs/architecture/DEPLOY.md](docs/architecture/DEPLOY.md) for **prototype on devlab** vs
**future production host**. `print.1fern.com` ingress cutover is deferred; this repo does not
modify home-lab.

## License

MIT — see [LICENSE](LICENSE).