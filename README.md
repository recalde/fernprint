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

## Studio categories

- **Asset labels** shares machine fields across the computer asset label, spec badge,
  field notes, asset plate, poster, and ticket. Switching styles retains edits.
- **Dog stickers** shares caption choices across five illustration styles.
- **Label** offers leftovers, parts / bin, found, port, and project labels.
- **List** offers grocery lists, tasks, ideas, and checklists. Use one line per row;
  `[x]` marks completed items and blank lines leave room to write (24 rows max).
- **Inspiration** combines preset or custom reminders on one sticker.
- **Panel** selects one or more house panels and/or a custom directory, keeps each
  draft separately, and prints one job per selected panel. A failed job stops the
  batch and reports progress; check history before retrying.
- **Journal** combines preset or custom labels, editable prompts, icons, and optional
  writing lines. Inspiration and Journal allow 1–20 entries. The sheet grows with
  its content; content exceeding 600 mm returns an error instead of being clipped.

Categories use `/studio/<category>` URLs. Existing `/edit/<template-id>` links open
corresponding categories; other templates remain under **More templates**. Drafts
last while the category is open; reloading starts from defaults.

Frontend tests require Node 22.18+ (`cd apps/web && npm test`); check TypeScript
with `npx tsc --noEmit`. Browser checks in `tests/browser/studio_smoke.py` require
Playwright/Chromium. Build the frontend first, start an isolated API with temporary
`DATABASE_URL`, `ARTIFACT_DIR`, and `FERNPRINT_VIRTUAL_DIR`, then run:

```bash
uv run --no-project --with playwright python tests/browser/studio_smoke.py \
  --base-url http://127.0.0.1:8051
```

The browser checks submit only virtual print jobs. Build the frontend before
running static route tests as well.

## Physical printing

Studio and the **ORGBRO X3 (devlab-01)** now use devlab's USB Bluetooth dongle
directly. Open the Studio on port **8050**, choose that printer, and print.
Adapter **58:D8:12:72:DE:39** is selected explicitly; the printer MAC is
**05:04:00:00:CF:D6**. Lyre is no longer in the print path.

Compose uses host networking for Linux RFCOMM sockets and keeps the website on
port 8050. It does not require a privileged container or an SSH key mount.
The image includes a checksum-pinned ThermalPrinterX3 tool and its MIT license.
The native development command above needs `FERNPRINT_X3_TRANSPORT=local`,
`FERNPRINT_X3_ADAPTER=58:D8:12:72:DE:39`, and a local
`FERNPRINT_X3_SCRIPT_PATH` pointing to that pinned tool to use this same route.

See [hardware setup and verification](docs/hardware/README.md). The explicitly
named `lyre-print-artifact.sh` and `pair-x3-lyre.sh` helpers are historical
rollback tools and still target Lyre when invoked.

## Deploy scope

See [docs/architecture/DEPLOY.md](docs/architecture/DEPLOY.md) for **prototype on devlab** vs
**future production host**. `print.1fern.com` ingress cutover is deferred; this repo does not
modify home-lab.

## License

MIT — see [LICENSE](LICENSE).
