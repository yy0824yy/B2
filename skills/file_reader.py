from __future__ import annotations

from skills.common_paths import resolve_checked_data_path


def file_reader(
    path: str,
    max_chars: int | None = 2000,
    *,
    data_root: str | None = None,
    max_file_size_mb: float | int | None = None,
    allowed_roots: list[str] | None = None,
) -> dict:
    if max_chars is None:
        max_chars = 2000
    if not isinstance(max_chars, int) or isinstance(max_chars, bool) or max_chars <= 0:
        raise ValueError("max_chars must be a positive integer")
    source, root = resolve_checked_data_path(
        path,
        data_root,
        allowed_roots=allowed_roots,
        max_file_size_mb=max_file_size_mb,
    )
    if source.suffix.lower() not in {".txt", ".md"}:
        raise ValueError("file_reader only supports .txt and .md files")
    if not source.is_file():
        raise FileNotFoundError(f"file not found: {path}")
    original = source.read_text(encoding="utf-8")
    content = original[:max_chars]
    return {
        "content": content,
        "num_chars": len(content),
        "source": source.relative_to(root).as_posix(),
        "truncated": len(original) > len(content),
    }
