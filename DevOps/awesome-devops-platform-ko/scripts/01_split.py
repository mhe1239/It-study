#!/usr/bin/env python3
"""Split the source markdown files into translation chunks."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT / "repo"
WORK = ROOT / "work"
CHUNKS_DIR = WORK / "chunks"
MANIFEST_PATH = WORK / "manifest.json"

FILES = ("README.md", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md")
HEADER_RE = re.compile(r"^(#{1,3})(?!#)")


def line_content(line: str) -> str:
    return line.rstrip("\r\n")


def is_fence_line(content: str) -> bool:
    return content.lstrip().startswith("```")


def build_sections(text: str) -> tuple[list[str] | None, list[list[str]]]:
    lines = text.splitlines(keepends=True)
    prefix: list[str] = []
    sections: list[list[str]] = []
    current: list[str] | None = None
    in_fence = False

    for line in lines:
        content = line_content(line)
        if is_fence_line(content):
            if current is None:
                prefix.append(line)
            else:
                current.append(line)
            in_fence = not in_fence
            continue
        if not in_fence and HEADER_RE.match(content):
            if current is not None:
                sections.append(current)
            current = [line]
        elif current is None:
            prefix.append(line)
        else:
            current.append(line)

    if current is not None:
        sections.append(current)
    return (prefix if prefix else None), sections


def partition_sections(sections: list[list[str]]) -> list[list[list[str]]]:
    """Partition consecutive sections into roughly 40-80 line groups."""
    if not sections:
        return []

    sizes = [len(section) for section in sections]
    n = len(sizes)

    def penalty(size: int) -> int:
        if size < 40:
            return (40 - size) ** 2
        if size > 80:
            return ((size - 80) ** 2) * 4
        return 0

    inf = float("inf")
    best = [inf] * (n + 1)
    previous = [-1] * (n + 1)
    best[0] = 0

    for i in range(1, n + 1):
        total = 0
        for j in range(i - 1, -1, -1):
            total += sizes[j]
            if total > 240 and j < i - 1:
                break
            candidate = best[j] + penalty(total)
            if candidate < best[i]:
                best[i] = candidate
                previous[i] = j

    groups: list[list[list[str]]] = []
    i = n
    while i > 0:
        j = previous[i]
        groups.append(sections[j:i])
        i = j
    groups.reverse()
    return groups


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


def load_old_manifest() -> dict:
    if not MANIFEST_PATH.exists():
        return {"files": {}, "chunks": {}}
    try:
        with MANIFEST_PATH.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return {"files": {}, "chunks": {}}
    if not isinstance(data, dict):
        return {"files": {}, "chunks": {}}
    files = data.get("files") if isinstance(data.get("files"), dict) else {}
    chunks = data.get("chunks") if isinstance(data.get("chunks"), dict) else {}
    return {"files": files, "chunks": chunks}


def main() -> None:
    old_manifest = load_old_manifest()
    old_chunks = old_manifest.get("chunks", {})

    file_chunks: dict[str, list[tuple[str, bytes]]] = {}
    original_bytes: dict[str, bytes] = {}

    for filename in FILES:
        raw = (REPO / filename).read_bytes()
        original_bytes[filename] = raw
        text = raw.decode("utf-8")

        preamble, header_sections = build_sections(text)
        groups: list[list[list[str]]] = []
        if preamble is not None:
            groups.append([preamble])
        groups.extend(partition_sections(header_sections))
        stem = Path(filename).stem
        chunks: list[tuple[str, bytes]] = []
        for index, group in enumerate(groups):
            chunk_text = "".join(
                "".join(section) for section in group
            )
            chunk_id = f"{stem}__{index:03d}"
            chunks.append((chunk_id, chunk_text.encode("utf-8")))
        file_chunks[filename] = chunks

    files_map: dict[str, list[str]] = {}
    chunks_map: dict[str, dict] = {}

    for filename in FILES:
        ids: list[str] = []
        for chunk_id, chunk_bytes in file_chunks[filename]:
            ids.append(chunk_id)
            chunk_path = CHUNKS_DIR / f"{chunk_id}.md"
            unchanged = False
            old_entry = old_chunks.get(chunk_id)
            if isinstance(old_entry, dict) and chunk_path.exists():
                try:
                    unchanged = chunk_path.read_bytes() == chunk_bytes
                except OSError:
                    unchanged = False

            if unchanged:
                entry = dict(old_entry)
                entry["file"] = filename
                entry.setdefault("status", "pending")
                entry.setdefault("attempts", 0)
                entry.setdefault("error", "")
            else:
                entry = {
                    "file": filename,
                    "status": "pending",
                    "attempts": 0,
                    "error": "",
                }
            chunks_map[chunk_id] = entry
            atomic_write_bytes(chunk_path, chunk_bytes)
        files_map[filename] = ids

    # The chunks must concatenate back to the original file, byte for byte.
    for filename in FILES:
        ids = files_map[filename]
        reconstructed = b"".join(
            (CHUNKS_DIR / f"{chunk_id}.md").read_bytes() for chunk_id in ids
        )
        assert reconstructed == original_bytes[filename], (
            f"{filename}: chunk concatenation does not match original"
        )

    manifest = {"files": files_map, "chunks": chunks_map}
    payload = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    atomic_write_bytes(MANIFEST_PATH, payload.encode("utf-8"))

    total = 0
    for filename in FILES:
        count = len(files_map[filename])
        total += count
        print(f"{filename}: {count} chunks")
    print(f"total: {total} chunks")


if __name__ == "__main__":
    main()
