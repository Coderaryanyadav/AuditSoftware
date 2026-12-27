#!/usr/bin/env python3
"""Export only essential PRAMAAN source code into a single untruncated TXT file."""
from __future__ import annotations

import os
from pathlib import Path

INCLUDE_ROOTS = ("backend/app", "backend/alembic/versions", "frontend/src", "desktop", "ops", "scripts")
INCLUDE_TOP_FILES = (
    "docker-compose.yml",
    ".env.example",
    ".github/workflows/ci.yml",
    "backend/Dockerfile",
    "backend/requirements.txt",
    "backend/ruff.toml",
    "frontend/Dockerfile",
    "frontend/next.config.mjs",
    "frontend/package.json",
    "frontend/tsconfig.json",
    "desktop/package.json",
    "desktop/electron-builder.yml",
    "start_rbia.command",
    "start_rbia.bat",
)
EXTS = {".py", ".ts", ".tsx", ".js", ".mjs", ".css", ".sh", ".sql", ".json", ".yml", ".yaml", ".toml", ".bat", ".command"}
IGNORE_DIRS = {"node_modules", "dist", "build", ".next", "__pycache__", ".venv", ".ruff_cache", "coverage"}
IGNORE_FILES = {"package-lock.json", "tsconfig.tsbuildinfo"}
OUTPUT_FILE = Path("pramaan_source_code.txt")


def collect_files() -> list[str]:
    files: list[str] = [f for f in INCLUDE_TOP_FILES if os.path.isfile(f)]
    for root_dir in INCLUDE_ROOTS:
        if not os.path.isdir(root_dir):
            continue
        for root, dirs, filenames in os.walk(root_dir):
            dirs[:] = sorted(d for d in dirs if d not in IGNORE_DIRS)
            for fn in sorted(filenames):
                if fn in IGNORE_FILES or fn.endswith(".md"):
                    continue
                if os.path.splitext(fn)[1] in EXTS:
                    p = os.path.join(root, fn)
                    if p not in files:
                        files.append(p)
    return sorted(set(files))


def main() -> None:
    files = collect_files()
    sep = "=" * 72
    with OUTPUT_FILE.open("w", encoding="utf-8") as out:
        out.write(f"PRAMAAN SOURCE CODE EXPORT ({len(files)} code files — no .md, no node_modules, no lockfiles)\n")
        out.write("FILES:\n" + "\n".join(f"  - {p}" for p in files) + "\n")
        for p in files:
            out.write(f"\n{sep}\nFILE: {p}\n{sep}\n")
            out.write(Path(p).read_text(encoding="utf-8", errors="ignore").rstrip() + "\n")
    size_kb = OUTPUT_FILE.stat().st_size / 1024
    print(f"Created {OUTPUT_FILE}: {len(files)} files, {size_kb:.1f} KB")


if __name__ == "__main__":
    main()
