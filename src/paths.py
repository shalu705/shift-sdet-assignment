import os
from pathlib import Path

def ensure_dir(path: str) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p

def expand_env(p: str) -> str:
    return os.path.expandvars(p)

def find_existing_file(candidates: list[str]) -> str | None:
    for c in candidates:
        c2 = expand_env(c)
        if os.path.exists(c2):
            return c2
    return None
