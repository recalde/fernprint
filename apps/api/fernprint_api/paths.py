from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]


def resolve_data_path(rel: Path) -> Path:
    return rel if rel.is_absolute() else REPO_ROOT / rel