# DEVLOG

## 2026-12-01 — Studio category deployment

- Deployed source commit `8ff0ffb` to the existing devlab-01 Compose service on
  port **8050**, built from a Git archive of the commit. Local uncommitted source
  edits were excluded from the image.
- Studio now groups asset labels, dog stickers, labels, lists, inspiration,
  panels, and journal labels into category editors.
- Verified container health, LAN hostname access, all seven category pages,
  preview rendering, custom journal labels, and mobile layout. Deployment
  verification submitted no print jobs.
- Retained the previous image as `fernprint-fernprint:before-studio-8ff0ffb`
  and saved a pre-deployment SQLite backup outside the repository.

## 2026-11-29

- Greenfield repo `recalde/fernprint` on devlab-01.
- Vertical slice: two templates, rendering pipeline, FastAPI, React Studio, virtual printer.
- Compose on port **8050**; data under `/home/recalde/workspaces/fernprint/data`.
- Ingress `print.1fern.com` intentionally not configured.