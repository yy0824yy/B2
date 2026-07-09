from __future__ import annotations

from pathlib import Path
from typing import Iterable

from skills import resolve_data_path
from skills.common_errors import OutputTooLargeError


def _normalize_allowed_roots(allowed_roots: list[str] | None) -> list[Path]:
    if allowed_roots is None:
        return []
    if not isinstance(allowed_roots, list):
        raise ValueError("allowed_roots must be a list of paths")

    roots: list[Path] = []
    for item in allowed_roots:
        if not isinstance(item, str) or not item.strip():
            raise ValueError("allowed_roots must contain non-empty path strings")
        roots.append(Path(item).resolve())
    return roots


def ensure_under_allowed_roots(path: Path, allowed_roots: list[str] | None) -> None:
    roots = _normalize_allowed_roots(allowed_roots)
    if not roots:
        return

    resolved = path.resolve()
    for root in roots:
        try:
            resolved.relative_to(root)
            return
        except ValueError:
            continue

    raise PermissionError(f"path is outside allowed roots: {path}")


def check_file_size(path: Path, max_file_size_mb: float | int | None) -> None:
    if max_file_size_mb is None:
        return
    if not isinstance(max_file_size_mb, (int, float)) or isinstance(max_file_size_mb, bool):
        raise ValueError("max_file_size_mb must be a positive number")
    if max_file_size_mb <= 0:
        raise ValueError("max_file_size_mb must be a positive number")

    if not path.is_file():
        return

    limit_bytes = max(1, int(float(max_file_size_mb) * 1024 * 1024))
    size_bytes = path.stat().st_size
    if size_bytes > limit_bytes:
        raise OutputTooLargeError(
            f"file size exceeds max_file_size_mb: {size_bytes} bytes > {limit_bytes} bytes"
        )


def resolve_checked_data_path(
    path: str,
    data_root: str | None,
    *,
    allowed_roots: list[str] | None = None,
    max_file_size_mb: float | int | None = None,
) -> tuple[Path, Path]:
    resolved_path, resolved_data_root = resolve_data_path(path, data_root)
    ensure_under_allowed_roots(resolved_path, allowed_roots)
    check_file_size(resolved_path, max_file_size_mb)
    return resolved_path, resolved_data_root
