import sys

import pytest
from httpx import ASGITransport, AsyncClient
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _fresh_api():
    for name in list(sys.modules):
        if name.startswith("fernprint_api"):
            del sys.modules[name]
    from fernprint_api.main import app

    return app


@pytest.fixture
async def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("ARTIFACT_DIR", str(tmp_path / "artifacts"))
    monkeypatch.setenv("FERNPRINT_VIRTUAL_DIR", str(tmp_path / "virtual"))
    monkeypatch.setenv("TEMPLATES_DIR", str(ROOT / "templates"))

    app = _fresh_api()
    from fernprint_api.db import Base, engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac, tmp_path


@pytest.mark.asyncio
async def test_api_templates(client):
    ac, _ = client
    r = await ac.get("/api/v1/templates")
    assert r.status_code == 200
    body = r.json()
    ids = {t["id"] for t in body}
    assert "notebook.project-header" in ids


@pytest.mark.asyncio
async def test_print_job_lifecycle(client):
    ac, _ = client
    tpl_id = "notebook.project-header"
    detail = await ac.get(f"/api/v1/templates/{tpl_id}")
    data = detail.json()["sample_data"]
    r = await ac.post(
        "/api/v1/print-jobs",
        json={"template_id": tpl_id, "data": data},
    )
    assert r.status_code == 200
    job = r.json()
    assert job["state"] == "CONFIRMED"


@pytest.mark.asyncio
async def test_idempotent_print(client):
    ac, tmp_path = client
    tpl_id = "notebook.project-header"
    detail = await ac.get(f"/api/v1/templates/{tpl_id}")
    data = detail.json()["sample_data"]
    key = "idem-1"
    r1 = await ac.post(
        "/api/v1/print-jobs",
        json={"template_id": tpl_id, "data": data, "idempotency_key": key},
    )
    r2 = await ac.post(
        "/api/v1/print-jobs",
        json={"template_id": tpl_id, "data": data, "idempotency_key": key},
    )
    assert r1.json()["id"] == r2.json()["id"]
    virtual = list((tmp_path / "virtual").glob("*.png"))
    assert len(virtual) == 1

@pytest.mark.asyncio
async def test_studio_deep_links_and_unknown_api(client):
    ac, _ = client
    from fernprint_api.main import _web_dist

    if not _web_dist.is_dir():
        pytest.skip("web build is required for static route checks")
    for path in ("/studio/assets", "/studio/journal", "/edit/computers.badge", "/history"):
        response = await ac.get(path)
        assert response.status_code == 200
        assert '<div id="root">' in response.text
    response = await ac.get("/api/v1/unknown")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_composed_sticker_preview_matches_virtual_print(client):
    ac, _ = client
    data = {
        "title": "My journal",
        "entries": [
            {"title": "Small wins", "body": "Shipped a project", "icon": "star"},
            {"title": "Next", "body": "Take a walk", "icon": "heart"},
        ],
        "writing_lines": True,
    }
    response = await ac.post("/api/v1/render/preview", json={
        "template_id": "journal.labels", "data": data,
    })
    assert response.status_code == 200
    preview = await ac.get(response.json()["preview_url"])
    response = await ac.post("/api/v1/print-jobs", json={
        "template_id": "journal.labels", "data": data, "printer_id": "virtual:default",
    })
    assert response.status_code == 200
    assert response.json()["state"] == "CONFIRMED"
    printed = await ac.get(response.json()["preview_url"])
    assert printed.content == preview.content

    response = await ac.post("/api/v1/render/preview", json={
        "template_id": "journal.labels", "data": {"entries": []},
    })
    assert response.status_code == 422
