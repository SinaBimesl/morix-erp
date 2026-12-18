"""Prevent forbidden spelling in application-owned copy, never normalize inputs."""

from pathlib import Path

from app.modules.users.permission_labels import LABELS, MODULE_TITLES
from app.modules.users.permissions import PERMISSIONS


def test_application_copy_convention():
    root = Path(__file__).resolve().parents[2]
    offenders = []
    forbidden = "\u0647\u0654"
    for directory in (root / "frontend/src", root / "backend/app", root / "tools/review"):
        for path in directory.rglob("*"):
            if path.suffix not in {".ts", ".tsx", ".py", ".html", ".json"}:
                continue
            for number, line in enumerate(path.read_text().splitlines(), 1):
                if forbidden in line:
                    offenders.append(f"{path.relative_to(root)}:{number}")
    assert offenders == []


def test_every_permission_has_persian_metadata():
    assert PERMISSIONS.keys() <= LABELS.keys()
    for code in PERMISSIONS:
        assert MODULE_TITLES[code.split(".")[0]]
        assert all(any("\u0600" <= char <= "\u06ff" for char in text) for text in LABELS[code])
