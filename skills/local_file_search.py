from __future__ import annotations

import math
import re
from difflib import SequenceMatcher
from pathlib import Path

from skills.common_paths import check_file_size, resolve_checked_data_path


SUPPORTED_EXTENSIONS = {".txt", ".md", ".csv", ".tsv", ".json", ".py"}
DEFAULT_EXTENSIONS = sorted(SUPPORTED_EXTENSIONS)


def _normalize_extensions(file_types: list[str] | None) -> set[str]:
    if file_types is None:
        return set(DEFAULT_EXTENSIONS)
    if not isinstance(file_types, list) or not file_types:
        raise ValueError("file_types must be a non-empty list")
    extensions = set()
    for item in file_types:
        if not isinstance(item, str) or not item.strip():
            raise ValueError("file_types must contain non-empty strings")
        extensions.add("." + item.strip().lower().lstrip("."))
    unsupported = extensions - SUPPORTED_EXTENSIONS
    if unsupported:
        raise ValueError(
            "unsupported file types: "
            + ", ".join(sorted(unsupported))
            + "; supported: "
            + ", ".join(sorted(SUPPORTED_EXTENSIONS))
        )
    return extensions


def _query_terms(query: str) -> list[str]:
    terms = [term.strip() for term in re.split(r"\s+", query.strip()) if term.strip()]
    if not terms:
        raise ValueError("query must contain at least one term")
    return terms


def _safe_read_text(
    path: Path,
    max_chars: int = 200_000,
    max_file_size_mb: float | int | None = None,
) -> str:
    check_file_size(path, max_file_size_mb)
    if path.stat().st_size > max_chars * 8:
        raise ValueError(f"file too large for local search: {path.name}")
    return path.read_text(encoding="utf-8", errors="ignore")


def _line_score(line: str, terms: list[str], idf: dict[str, float], query: str) -> float:
    lowered = line.casefold()
    score = 0.0
    for term in terms:
        term_l = term.casefold()
        tf = lowered.count(term_l)
        if tf:
            score += tf * idf.get(term_l, 1.0) * 10.0

    fuzzy = SequenceMatcher(None, query.casefold(), lowered).ratio()
    if fuzzy >= 0.35:
        score += fuzzy * 2.0

    return score


def _best_snippet(lines: list[str], terms: list[str], idf: dict[str, float], query: str, window: int = 1) -> tuple[str, int, int, float]:
    if not lines:
        return "", 1, 1, 0.0

    scored = []
    for idx, line in enumerate(lines):
        scored.append((idx, _line_score(line, terms, idf, query)))

    best_idx, best_score = max(scored, key=lambda item: item[1])
    if best_score <= 0:
        best_idx = 0

    start = max(0, best_idx - window)
    end = min(len(lines), best_idx + window + 1)
    snippet = " ".join(line.strip() for line in lines[start:end] if line.strip())
    snippet = re.sub(r"\s+", " ", snippet).strip()

    if len(snippet) > 240:
        snippet = snippet[:237] + "..."

    return snippet, start + 1, end, round(best_score, 4)


def _document_frequency(documents: list[dict], terms: list[str]) -> dict[str, int]:
    df = {term.casefold(): 0 for term in terms}
    for doc in documents:
        lowered = doc["text"].casefold()
        for term in terms:
            term_l = term.casefold()
            if term_l in lowered:
                df[term_l] += 1
    return df


def local_file_search(
    query: str,
    root_dir: str = "docs",
    file_types: list[str] | None = None,
    top_k: int = 5,
    *,
    data_root: str | None = None,
    max_file_size_mb: float | int | None = None,
    allowed_roots: list[str] | None = None,
) -> dict:
    """
    Search local files under the configured data root.

    Supports txt, md, csv, tsv, json and py files.
    Returns ranked matches with path, score, line range and snippet.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be a non-empty string")
    if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k <= 0:
        raise ValueError("top_k must be a positive integer")

    search_root, data_root_path = resolve_checked_data_path(
        root_dir,
        data_root,
        allowed_roots=allowed_roots,
        max_file_size_mb=None,
    )
    if not search_root.is_dir():
        raise FileNotFoundError(f"search directory not found: {root_dir}")

    extensions = _normalize_extensions(file_types)
    terms = _query_terms(query)

    documents = []
    for path in sorted(search_root.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in extensions:
            continue
        text = _safe_read_text(path, max_file_size_mb=max_file_size_mb)
        documents.append(
            {
                "path": path,
                "relative_path": path.relative_to(data_root_path).as_posix(),
                "text": text,
                "lines": text.splitlines(),
            }
        )

    if not documents:
        return {"matches": [], "results": []}

    df = _document_frequency(documents, terms)
    total_docs = len(documents)
    idf = {
        term.casefold(): math.log((total_docs + 1) / (df[term.casefold()] + 1)) + 1.0
        for term in terms
    }

    matches = []
    for doc in documents:
        lowered = doc["text"].casefold()
        filename = doc["path"].name.casefold()

        term_score = 0.0
        filename_score = 0.0
        for term in terms:
            term_l = term.casefold()
            term_score += lowered.count(term_l) * idf.get(term_l, 1.0) * 10.0
            if term_l in filename:
                filename_score += 5.0

        snippet, line_start, line_end, best_line_score = _best_snippet(
            doc["lines"], terms, idf, query
        )

        fuzzy_doc_score = SequenceMatcher(None, query.casefold(), lowered[:1000]).ratio()
        fuzzy_score = fuzzy_doc_score * 2.0 if fuzzy_doc_score >= 0.25 else 0.0

        score = term_score + filename_score + best_line_score + fuzzy_score
        if score <= 0:
            continue

        item = {
            "path": doc["relative_path"],
            "score": round(score, 4),
            "line_start": line_start,
            "line_end": line_end,
            "snippet": snippet,
        }
        matches.append(item)

    matches.sort(key=lambda item: (-item["score"], item["path"], item["line_start"]))
    top_matches = matches[:top_k]

    # Keep both keys for compatibility:
    # - matches: advanced task format
    # - results: old B3/basic demo format
    return {"matches": top_matches, "results": top_matches}
