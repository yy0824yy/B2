from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from skills.common_errors import (
    SandboxViolationError,
    OutputTooLargeError,
    UnsupportedFormatError,
    ValidationError,
    build_error,
)


def main() -> int:
    cases = [
        ("E_VALIDATION", ValidationError("missing required argument: path")),
        ("E_FILE_NOT_FOUND", FileNotFoundError("File not found: docs/missing.txt")),
        ("E_PERMISSION_DENIED", PermissionError("Permission denied: ../../root")),
        ("E_UNSUPPORTED_FORMAT", UnsupportedFormatError("unsupported format: xml")),
        ("E_TIMEOUT", TimeoutError("code execution timed out after 1 seconds")),
        ("E_SANDBOX_VIOLATION", SandboxViolationError("blocked import: socket")),
        ("E_RUNTIME", RuntimeError("unexpected runtime failure")),
        ("E_OUTPUT_TOO_LARGE", OutputTooLargeError("output too large: 10000 > 8000")),
        ("E_IO_TRANSIENT", BlockingIOError(11, "temporarily unavailable")),
    ]

    results = []
    passed = 0

    for expected_code, exc in cases:
        err = build_error(exc)
        ok = err.get("code") == expected_code
        if expected_code in {"E_TIMEOUT", "E_IO_TRANSIENT"}:
            ok = ok and err.get("retriable") is True
        results.append(
            {
                "expected_code": expected_code,
                "actual_code": err.get("code"),
                "exception_type": type(exc).__name__,
                "message": err.get("message"),
                "retriable": err.get("retriable"),
                "passed": ok,
            }
        )
        passed += int(ok)

    summary = {
        "total": len(cases),
        "passed": passed,
        "failed": len(cases) - passed,
        "all_passed": passed == len(cases),
        "results": results,
    }

    outdir = PROJECT_ROOT / "outputs" / "B2_error_code_check"
    outdir.mkdir(parents=True, exist_ok=True)

    summary_path = outdir / "error_code_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    md_lines = [
        "# B2 Unified Error Code Check",
        "",
        f"- Total: {summary['total']}",
        f"- Passed: {summary['passed']}",
        f"- Failed: {summary['failed']}",
        f"- All passed: {summary['all_passed']}",
        "",
        "| Expected | Actual | Exception | Retriable | Passed |",
        "|---|---|---|---:|---:|",
    ]

    for item in results:
        md_lines.append(
            f"| {item['expected_code']} | {item['actual_code']} | "
            f"{item['exception_type']} | {item['retriable']} | {item['passed']} |"
        )

    report_path = outdir / "error_code_report.md"
    report_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(summary_path)
    print(report_path)
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    return 0 if summary["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
