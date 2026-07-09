from __future__ import annotations

import json
from pathlib import Path

from skills.common_paths import resolve_checked_data_path
from skills.common_errors import UnsupportedFormatError


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GENERATED_DIR = PROJECT_ROOT / "outputs" / "generated"
SUFFIXES = {"markdown": ".md", "json": ".json"}


def _normalize_target_format(target_format: str) -> str:
    if not isinstance(target_format, str):
        raise ValueError("target_format must be a string")
    target = target_format.strip().lower()
    if target not in SUFFIXES:
        raise UnsupportedFormatError("target_format must be markdown or json")
    return target


def _normalize_max_chars(max_chars: int | None) -> int:
    if max_chars is None:
        return 2000
    if not isinstance(max_chars, int) or isinstance(max_chars, bool) or max_chars <= 0:
        raise ValueError("max_chars must be a positive integer")
    return max_chars


def _safe_generated_path(output_dir: str | None, output_filename: str, target_format: str) -> Path:
    if not isinstance(output_filename, str) or not output_filename.strip():
        raise ValueError("output_filename must be a non-empty string")

    base_dir = Path(output_dir).resolve() / "generated" if output_dir else DEFAULT_GENERATED_DIR.resolve()
    base_dir.mkdir(parents=True, exist_ok=True)

    # Drop any directory components to avoid path traversal through output_filename.
    raw_name = Path(output_filename.strip()).name
    suffix = SUFFIXES[target_format]
    stem = Path(raw_name).stem or "converted"

    candidate = base_dir / f"{stem}{suffix}"
    index = 1
    while candidate.exists():
        candidate = base_dir / f"{stem}({index}){suffix}"
        index += 1
    return candidate


def _to_markdown(source: str, content: str, truncated: bool) -> str:
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    bullet_lines = "\n".join(f"- {line}" for line in lines)
    if not bullet_lines:
        bullet_lines = "- EMPTY_CONTENT"
    return (
        f"# Converted File\n\n"
        f"- Source: `{source}`\n"
        f"- Truncated: `{str(truncated).lower()}`\n\n"
        f"## Content\n\n"
        f"{bullet_lines}\n"
    )


def _to_json(source: str, content: str, truncated: bool) -> str:
    payload = {
        "source": source,
        "content": content,
        "num_chars": len(content),
        "truncated": truncated,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def read_and_convert(
    path: str,
    target_format: str,
    output_filename: str,
    max_chars: int | None = 2000,
    *,
    data_root: str | None = None,
    output_dir: str | None = None,
    max_file_size_mb: float | int | None = None,
    allowed_roots: list[str] | None = None,
) -> dict:
    """
    Read a local txt/md file, truncate it, convert it to markdown/json, and write output.

    This is a composite Skill:
    file_reader-like read -> truncate -> format conversion -> output file generation.
    """
    target = _normalize_target_format(target_format)
    limit = _normalize_max_chars(max_chars)

    source_path, root = resolve_checked_data_path(
        path,
        data_root,
        allowed_roots=allowed_roots,
        max_file_size_mb=max_file_size_mb,
    )
    if source_path.suffix.lower() not in {".txt", ".md"}:
        raise UnsupportedFormatError("read_and_convert only supports .txt and .md source files")
    if not source_path.is_file():
        raise FileNotFoundError(f"file not found: {path}")

    original = source_path.read_text(encoding="utf-8")
    content = original[:limit]
    truncated = len(original) > len(content)
    relative_source = source_path.relative_to(root).as_posix()

    if target == "markdown":
        converted = _to_markdown(relative_source, content, truncated)
    else:
        converted = _to_json(relative_source, content, truncated)

    output_path = _safe_generated_path(output_dir, output_filename, target)
    output_path.write_text(converted, encoding="utf-8")

    return {
        "source": relative_source,
        "target_format": target,
        "output_path": str(output_path),
        "num_chars": len(content),
        "truncated": truncated,
    }
