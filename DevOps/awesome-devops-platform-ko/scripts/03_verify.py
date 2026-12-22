#!/usr/bin/env python3
"""Verify translated chunks against their source markdown chunks."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
CHUNKS_DIR = WORK / "chunks"
TRANSLATED_DIR = WORK / "translated"
MANIFEST_PATH = WORK / "manifest.json"
FAILED_REPORT_PATH = WORK / "failed_report.md"

MANIFEST_LOCK = threading.Lock()

URL_RE = re.compile(r"https?://[^\s<>\"')\]]+")
URL_TRAILING_PUNCTUATION = ".,;:!?"
HEADER_RE = re.compile(r"^(#{1,3})(?!#)")
LIST_MARKER_RE = re.compile(r"^\s*[-*] ")
HANGUL_RE = re.compile(r"[\u1100-\u11ff\u3130-\u318f\uac00-\ud7a3]")
ASCII_WORD_RE = re.compile(r"[A-Za-z]+")
HTML_TAG_RE = re.compile(r"<[A-Za-z!/][^>]*>")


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


def update_entries(updates: dict[str, tuple[str, str]]) -> None:
    if not updates:
        return
    with MANIFEST_LOCK:
        manifest = load_manifest_unlocked()
        chunks = manifest.setdefault("chunks", {})
        for chunk_id, (status, error) in updates.items():
            entry = chunks.get(chunk_id)
            if not isinstance(entry, dict):
                filename = ""
                for name, ids in manifest.get("files", {}).items():
                    if isinstance(ids, list) and chunk_id in ids:
                        filename = name
                        break
                entry = {
                    "file": filename,
                    "status": "pending",
                    "attempts": 0,
                    "error": "",
                }
                chunks[chunk_id] = entry
            entry["status"] = status
            entry["error"] = one_line(error)
        save_manifest_unlocked(manifest)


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


def extract_urls(text: str) -> list[str]:
    urls: list[str] = []
    for match in URL_RE.finditer(text):
        url = match.group(0).rstrip(URL_TRAILING_PUNCTUATION)
        if url:
            urls.append(url)
    return sorted(urls)


def analyze_lines(lines: list[str]) -> tuple[dict, list[bool]]:
    in_fence = False
    fence_count = 0
    list_count = 0
    header_counts = {1: 0, 2: 0, 3: 0}
    inline_backticks = 0
    outside_fence: list[bool] = []

    for line in lines:
        is_fence = line.lstrip().startswith("```")
        if LIST_MARKER_RE.match(line):
            list_count += 1
        if is_fence:
            fence_count += 1
            in_fence = not in_fence
            outside_fence.append(False)
            continue
        if in_fence:
            outside_fence.append(False)
            continue
        outside_fence.append(True)
        header_match = HEADER_RE.match(line)
        if header_match:
            level = len(header_match.group(1))
            header_counts[level] += 1
        inline_backticks += line.count("`")

    info = {
        "fence_count": fence_count,
        "list_count": list_count,
        "header_counts": header_counts,
        "inline_backticks": inline_backticks,
    }
    return info, outside_fence


def is_table_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if stripped.startswith("|"):
        return True
    if stripped.count("|") >= 2:
        return True
    if re.fullmatch(r"[\s|:\-]+", stripped) and "|" in stripped:
        return True
    return " | " in stripped


def is_html_line(line: str) -> bool:
    stripped = line.strip()
    return (
        HTML_TAG_RE.match(stripped) is not None
        or stripped.startswith("<!--")
    )


def is_badge_line(line: str) -> bool:
    stripped = line.strip()
    if stripped.startswith("[![") or stripped.startswith("!["):
        return True
    if "[![" in stripped:
        return True
    lower = stripped.lower()
    if ("shields.io" in lower or "badge" in lower) and (
        "![" in stripped or "<img" in lower
    ):
        return True
    return False


def is_url_only_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped or "http://" not in stripped and "https://" not in stripped:
        return False
    remainder = URL_RE.sub("", stripped)
    remainder = re.sub(r"[\s\-*_.,:;|()\[\]<>!?'\"]", "", remainder)
    return remainder == ""


# a bare '- [Name](url)' item is a proper noun (TOC entry, tool name): keeping it in English is correct
LINK_ONLY_ITEM_RE = re.compile(r'^\s*[-*]\s+\[[^\]]+\]\([^)]+\)\s*$')


def is_exempt_unchanged_line(line: str) -> bool:
    return (
        is_url_only_line(line)
        or is_table_line(line)
        or is_html_line(line)
        or is_badge_line(line)
        or LINK_ONLY_ITEM_RE.match(line) is not None
    )


def verify_texts(source_text: str, translation_text: str) -> tuple[bool, str]:
    if not translation_text.strip():
        return False, "empty translation"

    source_lines = source_text.splitlines()
    translation_lines = translation_text.splitlines()
    reasons: list[str] = []

    if extract_urls(source_text) != extract_urls(translation_text):
        reasons.append("URL mismatch")

    source_info, source_outside = analyze_lines(source_lines)
    translation_info, translation_outside = analyze_lines(translation_lines)

    if source_info["fence_count"] != translation_info["fence_count"]:
        reasons.append("code fence count mismatch")
    if source_info["list_count"] != translation_info["list_count"]:
        reasons.append("list marker count mismatch")
    if source_info["header_counts"] != translation_info["header_counts"]:
        reasons.append("header count mismatch")

    if abs(len(source_lines) - len(translation_lines)) > 2:
        reasons.append("line count mismatch")

    source_prose_lines = {
        line
        for line, is_outside in zip(source_lines, source_outside)
        if is_outside
    }
    for index, translation_line in enumerate(translation_lines):
        if not translation_outside[index]:
            continue
        if translation_line not in source_prose_lines:
            continue
        if len(translation_line) <= 25:
            continue
        if HANGUL_RE.search(translation_line):
            continue
        prose = re.sub(r'`[^`]*`|\[[^\]]*\]\([^)]*\)', ' ', translation_line)  # code spans and link names are not prose
        if len(ASCII_WORD_RE.findall(prose)) < 5:
            continue
        if is_exempt_unchanged_line(translation_line):
            continue
        reasons.append(f"untranslated line {index + 1}")
        break

    if source_info["inline_backticks"] != translation_info["inline_backticks"]:
        reasons.append("inline-code backtick count mismatch")

    if reasons:
        return False, one_line("; ".join(reasons))
    return True, ""


def verify_chunk(chunk_id: str) -> tuple[bool, str]:
    source_path = CHUNKS_DIR / f"{chunk_id}.md"
    translation_path = TRANSLATED_DIR / f"{chunk_id}.md"
    try:
        source_text = source_path.read_bytes().decode("utf-8")
    except Exception as exc:  # noqa: BLE001
        return False, one_line(f"source read failed: {exc}")
    try:
        translation_text = translation_path.read_bytes().decode("utf-8")
    except Exception as exc:  # noqa: BLE001
        return False, one_line(f"translation read failed: {exc}")
    return verify_texts(source_text, translation_text)


def load_translate_module():
    script_path = Path(__file__).resolve().parent / "02_translate.py"
    spec = importlib.util.spec_from_file_location("translate_module_02", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load 02_translate.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def get_attempts(entry: dict) -> int:
    try:
        return int(entry.get("attempts", 0))
    except (TypeError, ValueError):
        return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retranslate", action="store_true")
    args = parser.parse_args()

    manifest = load_manifest()
    chunks = manifest.get("chunks", {})

    updates: dict[str, tuple[str, str]] = {}
    for chunk_id in ordered_chunk_ids(manifest):
        entry = chunks.get(chunk_id)
        if not isinstance(entry, dict):
            continue
        if entry.get("status") not in ("translated", "done", "failed"):
            continue
        if not (TRANSLATED_DIR / f"{chunk_id}.md").exists():
            continue
        ok, reason = verify_chunk(chunk_id)
        updates[chunk_id] = ("done", "") if ok else ("failed", reason)
    update_entries(updates)

    if args.retranslate:
        translate_module = load_translate_module()
        manifest = load_manifest()
        chunks = manifest.get("chunks", {})
        retry_ids: list[str] = []
        for chunk_id in ordered_chunk_ids(manifest):
            entry = chunks.get(chunk_id)
            if not isinstance(entry, dict):
                continue
            if entry.get("status") != "failed":
                continue
            if get_attempts(entry) < 2:
                retry_ids.append(chunk_id)

        for chunk_id in retry_ids:
            ok, _reason = translate_module.translate_chunk(chunk_id)
            if not ok:
                continue
            verify_ok, verify_reason = verify_chunk(chunk_id)
            update_entries(
                {
                    chunk_id: (
                        ("done", "")
                        if verify_ok
                        else ("failed", verify_reason)
                    )
                }
            )

    final_manifest = load_manifest()
    final_chunks = final_manifest.get("chunks", {})

    passed = 0
    failed_lines: list[tuple[str, str]] = []
    failed_twice: list[tuple[str, str]] = []

    for chunk_id in ordered_chunk_ids(final_manifest):
        entry = final_chunks.get(chunk_id)
        if not isinstance(entry, dict):
            continue
        status = entry.get("status")
        if status == "done":
            passed += 1
        elif status == "failed":
            reason = one_line(entry.get("error") or "failed")
            failed_lines.append((chunk_id, reason))
            if get_attempts(entry) >= 2:
                failed_twice.append((chunk_id, reason))

    if failed_twice:
        report = "".join(
            f"{chunk_id}: {reason}\n" for chunk_id, reason in failed_twice
        )
        atomic_write_bytes(FAILED_REPORT_PATH, report.encode("utf-8"))
    elif FAILED_REPORT_PATH.exists():
        try:
            FAILED_REPORT_PATH.unlink()
        except OSError:
            pass

    print(f"passed: {passed} failed: {len(failed_lines)}")
    for chunk_id, reason in failed_lines:
        print(f"{chunk_id}: {reason}")


if __name__ == "__main__":
    main()
