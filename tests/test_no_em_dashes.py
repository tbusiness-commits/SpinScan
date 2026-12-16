"""SPEC Section 0: never use em dashes in UI text, docs or messages."""

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {".py", ".md", ".txt", ".toml", ".bat", ".json", ".ini", ".cfg", ".qss"}
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "build", "dist", "fonts"}
EM_DASH = chr(0x2014)  # built from its code so this file does not contain one


def test_no_em_dashes_anywhere_in_repo():
    offenders = []
    for path in REPO.rglob("*"):
        if path.suffix not in TEXT_SUFFIXES or not path.is_file():
            continue
        if any(part in SKIP_DIRS or part.endswith(".egg-info") for part in path.relative_to(REPO).parts):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if EM_DASH in line:
                offenders.append(f"{path.relative_to(REPO)}:{number}")
    assert not offenders, "Em dashes found (SPEC Section 0): " + ", ".join(offenders)
