#!/usr/bin/env python3
"""Translate pending/failed markdown chunks with opencode."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
CHUNKS_DIR = WORK / "chunks"
TRANSLATED_DIR = WORK / "translated"
GLOSSARY_PATH = WORK / "glossary.md"
MANIFEST_PATH = WORK / "manifest.json"

MODEL = "opencode-go/deepseek-v4.1-flash"
PROMPT_SEPARATOR = "\n\n---\n번역할 마크다운:\n"
TIMEOUT_SECONDS = 600
RETRY_DELAYS = (2, 4)
MAX_ATTEMPTS = 3

MANIFEST_LOCK = threading.Lock()

ANSI_ESCAPE_RE = re.compile(
    r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\)|[@-Z\\-_])"
)
OPEN_MARKDOWN_FENCE_RE = re.compile(r"```\s*markdown", re.IGNORECASE)


def one_line(value: object) -> str:
    return " ".join(str(value or "").split())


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


def load_manifest_unlocked() -> dict:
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


def load_manifest() -> dict:
    with MANIFEST_LOCK:
        return load_manifest_unlocked()


def save_manifest_unlocked(manifest: dict) -> None:
    payload = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    atomic_write_bytes(MANIFEST_PATH, payload.encode("utf-8"))


def _find_file_for_chunk(manifest: dict, chunk_id: str) -> str:
    for filename, ids in manifest.get("files", {}).items():
        if isinstance(ids, list) and chunk_id in ids:
            return filename
    return ""


def update_manifest_entry(
    chunk_id: str,
    *,
    status: str | None = None,
    error: str | None = None,
    increment_attempts: bool = False,
) -> dict:
    with MANIFEST_LOCK:
        manifest = load_manifest_unlocked()
        chunks = manifest.setdefault("chunks", {})
        entry = chunks.get(chunk_id)
        if not isinstance(entry, dict):
            entry = {
                "file": _find_file_for_chunk(manifest, chunk_id),
                "status": "pending",
                "attempts": 0,
                "error": "",
            }
            chunks[chunk_id] = entry
        if status is not None:
            entry["status"] = status
        if error is not None:
            entry["error"] = one_line(error)
        if increment_attempts:
            try:
                entry["attempts"] = int(entry.get("attempts", 0)) + 1
            except (TypeError, ValueError):
                entry["attempts"] = 1
        save_manifest_unlocked(manifest)
        return dict(entry)


def count_trailing_newlines(text: str) -> int:
    match = re.search(r"(?:\r\n|\n|\r)+$", text)
    if not match:
        return 0
    return len(re.findall(r"\r\n|\n|\r", match.group(0)))


def clean_translation(raw: object, source_text: str) -> str:
    if isinstance(raw, bytes):
        text = raw.decode("utf-8", errors="replace")
    elif raw is None:
        text = ""
    else:
        text = str(raw)

    text = ANSI_ESCAPE_RE.sub("", text)
    text = text.replace("\r", "")

    # Drop leading banner lines starting with '>' and surrounding blank lines.
    lines = text.splitlines(keepends=True)
    index = 0
    while index < len(lines):
        stripped = lines[index].strip()
        if stripped == "" or lines[index].startswith(">"):
            index += 1
            continue
        break
    lines = lines[index:]
    text = "".join(lines)

    # Remove one outer ```markdown fence only when it wraps the whole answer.
    lines = text.splitlines(keepends=True)
    nonblank = [i for i, line in enumerate(lines) if line.strip()]
    if len(nonblank) >= 2:
        first, last = nonblank[0], nonblank[-1]
        if (
            OPEN_MARKDOWN_FENCE_RE.fullmatch(lines[first].strip())
            and lines[last].strip() == "```"
        ):
            del lines[last]
            del lines[first]
            text = "".join(lines)

    if not text.strip():
        return ""

    trailing = count_trailing_newlines(source_text)
    return text.rstrip("\n") + ("\n" * trailing)


def run_opencode(prompt: str) -> subprocess.CompletedProcess:
    command = ["opencode", "run", "-m", MODEL, prompt]
    with tempfile.TemporaryDirectory(prefix="opencode-translate-") as temp_dir:
        return subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=temp_dir,
            timeout=TIMEOUT_SECONDS,
            encoding="utf-8",
            errors="replace",
        )


def call_opencode_with_retries(
    prompt: str, source_text: str
) -> tuple[str | None, str]:
    last_error = "translation failed"
    for attempt_index in range(MAX_ATTEMPTS):
        try:
            completed = run_opencode(prompt)
        except subprocess.TimeoutExpired:
            last_error = "timeout"
        except Exception as exc:  # noqa: BLE001 - report a concise one-line reason
            last_error = f"execution failed: {one_line(exc)}"
        else:
            if completed.returncode != 0:
                last_error = f"exit code {completed.returncode}"
            else:
                cleaned = clean_translation(completed.stdout, source_text)
                if not cleaned.strip():
                    last_error = "empty output"
                else:
                    return cleaned, ""

        if attempt_index < MAX_ATTEMPTS - 1:
            time.sleep(RETRY_DELAYS[attempt_index])

    return None, one_line(last_error)


def translate_chunk(chunk_id: str) -> tuple[bool, str]:
    try:
        source_text = (CHUNKS_DIR / f"{chunk_id}.md").read_bytes().decode("utf-8")
    except Exception as exc:  # noqa: BLE001
        reason = one_line(f"source read failed: {exc}")
        update_manifest_entry(
            chunk_id, status="failed", error=reason, increment_attempts=True
        )
        return False, reason

    try:
        glossary = GLOSSARY_PATH.read_bytes().decode("utf-8")
    except Exception as exc:  # noqa: BLE001
        reason = one_line(f"glossary read failed: {exc}")
        update_manifest_entry(
            chunk_id, status="failed", error=reason, increment_attempts=True
        )
        return False, reason

    prompt = glossary + PROMPT_SEPARATOR + source_text
    cleaned, reason = call_opencode_with_retries(prompt, source_text)
    if cleaned is None:
        reason = one_line(reason or "translation failed")
        update_manifest_entry(
            chunk_id, status="failed", error=reason, increment_attempts=True
        )
        return False, reason

    try:
        atomic_write_bytes(
            TRANSLATED_DIR / f"{chunk_id}.md", cleaned.encode("utf-8")
        )
    except Exception as exc:  # noqa: BLE001
        reason = one_line(f"write failed: {exc}")
        update_manifest_entry(
            chunk_id, status="failed", error=reason, increment_attempts=True
        )
        return False, reason

    update_manifest_entry(
        chunk_id, status="translated", error="", increment_attempts=True
    )
    return True, ""


def _safe_translate_chunk(chunk_id: str) -> tuple[bool, str]:
    try:
        return translate_chunk(chunk_id)
    except Exception as exc:  # noqa: BLE001
        reason = one_line(f"internal error: {exc}")
        try:
            update_manifest_entry(
                chunk_id, status="failed", error=reason, increment_attempts=True
            )
        except Exception:  # noqa: BLE001
            pass
        return False, reason


def ordered_chunk_ids(manifest: dict) -> list[str]:
    ordered: list[str] = []
    seen: set[str] = set()
    for ids in manifest.get("files", {}).values():
        if not isinstance(ids, list):
            continue
        for chunk_id in ids:
            if chunk_id not in seen:
                seen.add(chunk_id)
                ordered.append(chunk_id)
    for chunk_id in manifest.get("chunks", {}):
        if chunk_id not in seen:
            seen.add(chunk_id)
            ordered.append(chunk_id)
    return ordered


def select_candidates(
    manifest: dict, only: list[str] | None, limit: int | None
) -> list[str]:
    chunks = manifest.get("chunks", {})
    only_set = set(only) if only else None
    candidates: list[str] = []
    for chunk_id in ordered_chunk_ids(manifest):
        entry = chunks.get(chunk_id)
        if not isinstance(entry, dict):
            continue
        if entry.get("status") not in ("pending", "failed"):
            continue
        if only_set is not None and chunk_id not in only_set:
            continue
        candidates.append(chunk_id)
    if limit is not None:
        candidates = candidates[: max(0, limit)]
    return candidates


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", default=None, metavar="ID")
    parser.add_argument("--limit", type=int, default=None, metavar="N")
    parser.add_argument("--workers", type=int, default=4, metavar="N")
    args = parser.parse_args()

    manifest = load_manifest()
    candidates = select_candidates(manifest, args.only, args.limit)

    results: list[tuple[bool, str]] = []
    if candidates:
        workers = max(1, args.workers)
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=workers
        ) as executor:
            results = list(executor.map(_safe_translate_chunk, candidates))

    succeeded = sum(1 for ok, _reason in results if ok)
    failures = [
        (chunk_id, reason)
        for chunk_id, (ok, reason) in zip(candidates, results)
        if not ok
    ]
    print(f"translated: {succeeded} failed: {len(failures)}")
    for chunk_id, reason in failures:
        print(f"{chunk_id}: {one_line(reason) or 'translation failed'}")


if __name__ == "__main__":
    main()
