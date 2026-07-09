from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUMMARY_PATH = ROOT / "outputs" / "B2_final_regression" / "regression_summary.json"
REPORT_PATH = ROOT / "outputs" / "B2_final_regression" / "regression_report.md"

GROUPS = {
    "Error Codes": ["error_code_check"],
    "Basic Skills": [
        "basic_calculator",
        "basic_file_reader",
        "basic_table_analyzer",
        "basic_format_converter",
        "basic_local_file_search",
    ],
    "Advanced Search": [
        "advanced_local_file_search",
        "local_file_search_escape",
    ],
    "Composite Skill": [
        "read_and_convert",
        "read_and_convert_error",
    ],
    "Code Executor Safety": [
        "code_executor_normal",
        "code_executor_sandbox",
        "code_executor_timeout",
        "code_executor_output_large",
    ],
    "B3 Interface": [
        "b3_advanced_schema",
        "b3_read_and_convert",
        "b3_code_executor_disabled",
        "b3_code_executor_enabled",
    ],
}


def status_icon(passed: bool) -> str:
    return "PASS" if passed else "FAIL"


def main() -> int:
    data = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    results = data.get("results", [])
    by_name = {item["name"]: item for item in results}

    lines: list[str] = []
    lines.append("# B2 Final Regression Report")
    lines.append("")
    lines.append("## Overall Summary")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|---|---:|")
    lines.append(f"| Total cases | {data.get('total')} |")
    lines.append(f"| Passed | {data.get('passed')} |")
    lines.append(f"| Failed | {data.get('failed')} |")
    lines.append(f"| All passed | {data.get('all_passed')} |")
    lines.append("")
    lines.append("## Grouped Results")
    lines.append("")

    used = set()

    for group_name, case_names in GROUPS.items():
        group_items = [by_name[name] for name in case_names if name in by_name]
        group_passed = sum(1 for item in group_items if item.get("passed"))
        group_total = len(group_items)

        lines.append(f"### {group_name}")
        lines.append("")
        lines.append(f"Group result: **{group_passed}/{group_total} passed**")
        lines.append("")
        lines.append("| Case | Status | Reason |")
        lines.append("|---|---|---|")

        for item in group_items:
            used.add(item["name"])
            lines.append(
                f"| `{item['name']}` | {status_icon(bool(item.get('passed')))} | {item.get('reason', '')} |"
            )

        lines.append("")

    remaining = [item for item in results if item["name"] not in used]
    if remaining:
        lines.append("### Other Cases")
        lines.append("")
        lines.append("| Case | Status | Reason |")
        lines.append("|---|---|---|")
        for item in remaining:
            lines.append(
                f"| `{item['name']}` | {status_icon(bool(item.get('passed')))} | {item.get('reason', '')} |"
            )
        lines.append("")

    lines.append("## Evidence Files")
    lines.append("")
    lines.append("- `outputs/B2_final_regression/regression_summary.json`")
    lines.append("- `outputs/B2_final_regression/regression_report.md`")
    lines.append("- `outputs/B2_final_regression/logs/`")
    lines.append("- `outputs/B2_error_code_check/error_code_summary.json`")
    lines.append("")
    lines.append("## Conclusion")
    lines.append("")
    if data.get("all_passed"):
        lines.append("All B2 basic, advanced, safety, and B3-interface regression cases passed.")
    else:
        lines.append("Some B2 regression cases failed. Please inspect the failed cases above and their logs.")
    lines.append("")

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(REPORT_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
