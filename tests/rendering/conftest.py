from pathlib import Path

import pytest

from fernprint_templates import load_all_templates

ROOT = Path(__file__).resolve().parents[2]
GOLDEN_DIR = Path(__file__).parent / "golden"


@pytest.fixture(scope="session")
def templates():
    return load_all_templates(ROOT / "templates")


@pytest.fixture
def golden_dir():
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    return GOLDEN_DIR