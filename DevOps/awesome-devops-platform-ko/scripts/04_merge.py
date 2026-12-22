#!/usr/bin/env python3
"""Merge translated chunks into output markdown files when all are done."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
TRANSLATED_DIR = WORK / "translated"
OUTPUT_DIR = ROOT / "output"
MANIFEST_PATH = WORK / "manifest.json"


def atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def load_manifest() -> dict:
    if not MANIFEST_PATH.exists():
        return {"files": {}, "chunks": {}}
    try:
        with MANIFEST_PATH.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return {"files": {}, "chunks": {}}
    if not isinstance(data, dict):
        return {"files": {}, "chunks": {}}
    if not isinstance(data.get("files"), dict):
        data["files"] = {}
    if not isinstance(data.get("chunks"), dict):
        data["chunks"] = {}
    return data


def output_name(filename: str) -> str:
    path = Path(filename)
    return f"{path.stem}.ko{path.suffix}"


def main() -> None:
    manifest = load_manifest()
    chunks = manifest.get("chunks", {})

    for filename, chunk_ids in manifest.get("files", {}).items():
        ids = chunk_ids if isinstance(chunk_ids, list) else []
        blocking: list[str] = []
        for chunk_id in ids:
            entry = chunks.get(chunk_id)
            status = entry.get("status") if isinstance(entry, dict) else None
            exists = (TRANSLATED_DIR / f"{chunk_id}.md").exists()
            if status != "done" or not exists:
                blocking.append(chunk_id)

        if blocking:
            print(f"{filename} blocked by: {', '.join(blocking)}")
            continue

        merged = b"".join(
            (TRANSLATED_DIR / f"{chunk_id}.md").read_bytes() for chunk_id in ids
        )
        destination = OUTPUT_DIR / output_name(filename)
        atomic_write_bytes(destination, merged)
        print(f"written: output/{output_name(filename)}")


if __name__ == "__main__":
    main()
