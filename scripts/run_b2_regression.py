from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Callable, Any

ROOT = Path(__file__).resolve().parents[1]
CODE_DIR = ROOT / "code"
PYTHON = "/opt/conda/envs/agent/bin/python"
OUT = ROOT / "outputs" / "B2_final_regression"
LOGS = OUT / "logs"

OUT.mkdir(parents=True, exist_ok=True)
LOGS.mkdir(parents=True, exist_ok=True)

results: list[dict[str, Any]] = []


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_log(name: str, stdout: str, stderr: str) -> tuple[str, str]:
    safe = name.replace("/", "_").replace(" ", "_")
    stdout_path = LOGS / f"{safe}.stdout.txt"
    stderr_path = LOGS / f"{safe}.stderr.txt"
    stdout_path.write_text(stdout, encoding="utf-8")
    stderr_path.write_text(stderr, encoding="utf-8")
    return str(stdout_path.relative_to(ROOT)), str(stderr_path.relative_to(ROOT))


def record(name: str, passed: bool, reason: str, stdout_path: str = "", stderr_path: str = "") -> None:
    results.append(
        {
            "name": name,
            "passed": passed,
            "reason": reason,
            "stdout_log": stdout_path,
            "stderr_log": stderr_path,
        }
    )


def run_cmd(name: str, cmd: list[str], check_fn: Callable[[], tuple[bool, str]]) -> None:
    proc = subprocess.run(cmd, cwd=CODE_DIR, capture_output=True, text=True)
    stdout_path, stderr_path = write_log(name, proc.stdout, proc.stderr)

    if proc.returncode != 0:
        record(name, False, f"command failed with exit code {proc.returncode}", stdout_path, stderr_path)
        return

    try:
        ok, reason = check_fn()
    except Exception as exc:
        record(name, False, f"check failed: {type(exc).__name__}: {exc}", stdout_path, stderr_path)
        return

    record(name, ok, reason, stdout_path, stderr_path)


def b2_cmd(skill: str, input_file: str, out_subdir: str) -> list[str]:
    return [
        PYTHON,
        "b2_run_skill.py",
        "--skill",
        skill,
        "--input",
        f"../data/tool_inputs/{input_file}",
        "--outdir",
        f"../outputs/B2_final_regression/{out_subdir}",
    ]


def b2_result(skill: str, out_subdir: str) -> Path:
    return OUT / out_subdir / f"{skill}_result.json"


def check_skill_success(skill: str, out_subdir: str) -> tuple[bool, str]:
    data = load_json(b2_result(skill, out_subdir))
    ok = data.get("status") == "success" and data.get("error") is None
    return ok, f"status={data.get('status')}"


def check_skill_error(skill: str, out_subdir: str, expected_code: str) -> tuple[bool, str]:
    data = load_json(b2_result(skill, out_subdir))
    err = data.get("error") or {}
    ok = data.get("status") == "error" and err.get("code") == expected_code
    return ok, f"status={data.get('status')}, code={err.get('code')}"


def first_existing(*names: str) -> str | None:
    for name in names:
        if (ROOT / "data" / "tool_inputs" / name).exists():
            return name
    return None


def run_b2_case(name: str, skill: str, input_file: str, out_subdir: str, checker: Callable[[], tuple[bool, str]]) -> None:
    if not (ROOT / "data" / "tool_inputs" / input_file).exists():
        record(name, False, f"missing input file: data/tool_inputs/{input_file}")
        return
    run_cmd(name, b2_cmd(skill, input_file, out_subdir), checker)


def check_error_code_script() -> None:
    proc = subprocess.run([PYTHON, str(ROOT / "scripts" / "check_b2_error_codes.py")], cwd=ROOT, capture_output=True, text=True)
    stdout_path, stderr_path = write_log("error_code_check", proc.stdout, proc.stderr)
    summary_path = ROOT / "outputs" / "B2_error_code_check" / "error_code_summary.json"
    if proc.returncode != 0:
        record("error_code_check", False, f"command failed with exit code {proc.returncode}", stdout_path, stderr_path)
        return
    data = load_json(summary_path)
    ok = data.get("all_passed") is True and data.get("passed") == 9
    record("error_code_check", ok, f"passed={data.get('passed')}, total={data.get('total')}", stdout_path, stderr_path)


def b3_schema_case() -> None:
    outdir = OUT / "b3_schema"
    cmd = [
        PYTHON,
        "b3_tool_layer.py",
        "--tools_config",
        "../configs/tools.yaml",
        "--toolset",
        "advanced_tools",
        "--export_schema",
        "--outdir",
        str(outdir),
    ]

    def check() -> tuple[bool, str]:
        schema_path = outdir / "tools_schema.json"
        text = schema_path.read_text(encoding="utf-8")
        ok = "read_and_convert" in text and "code_executor" in text
        return ok, "advanced schema contains read_and_convert and code_executor" if ok else "missing advanced tools"

    run_cmd("b3_advanced_schema", cmd, check)


def b3_execute_case(name: str, tools_config: str, tool_calls_file: str, out_subdir: str, expected_tool_status: str, expected_skill_status: str, expected_error_code: str | None = None) -> None:
    outdir = OUT / out_subdir
    msg_path = ROOT / "data" / "messages" / tool_calls_file
    if not msg_path.exists():
        record(name, False, f"missing tool_calls file: data/messages/{tool_calls_file}")
        return

    cmd = [
        PYTHON,
        "b3_tool_layer.py",
        "--tools_config",
        f"../configs/{tools_config}",
        "--toolset",
        "advanced_tools",
        "--tool_calls",
        f"../data/messages/{tool_calls_file}",
        "--execute",
        "--outdir",
        str(outdir),
    ]

    def check() -> tuple[bool, str]:
        messages = load_json(outdir / "tool_messages.json")
        if not messages:
            return False, "empty tool_messages"
        msg = messages[0]
        content = json.loads(msg.get("content", "{}"))
        err = content.get("error") or {}
        ok = (
            msg.get("status") == expected_tool_status
            and content.get("status") == expected_skill_status
        )
        if expected_error_code is not None:
            ok = ok and err.get("code") == expected_error_code
        reason = (
            f"tool_status={msg.get('status')}, "
            f"skill_status={content.get('status')}, "
            f"error_code={err.get('code')}"
        )
        return ok, reason

    run_cmd(name, cmd, check)


def main() -> int:
    check_error_code_script()

    basic_cases = [
        ("basic_calculator", "calculator", "tool_input_calculator.json", "basic_calculator"),
        ("basic_file_reader", "file_reader", "tool_input_file_reader.json", "basic_file_reader"),
        ("basic_table_analyzer", "table_analyzer", "tool_input_table_analyzer.json", "basic_table_analyzer"),
        ("basic_format_converter", "format_converter", "tool_input_format_converter.json", "basic_format_converter"),
    ]

    local_basic_input = first_existing("tool_input_file_search.json", "tool_input_local_file_search.json")
    if local_basic_input:
        basic_cases.append(("basic_local_file_search", "local_file_search", local_basic_input, "basic_local_file_search"))
    else:
        record("basic_local_file_search", False, "missing basic local_file_search input file")

    for name, skill, input_file, out_subdir in basic_cases:
        run_b2_case(name, skill, input_file, out_subdir, lambda s=skill, o=out_subdir: check_skill_success(s, o))

    run_b2_case(
        "advanced_local_file_search",
        "local_file_search",
        "tool_input_local_file_search_advanced.json",
        "advanced_local_file_search",
        lambda: check_skill_success("local_file_search", "advanced_local_file_search"),
    )

    run_b2_case(
        "local_file_search_escape",
        "local_file_search",
        "tool_input_local_file_search_escape.json",
        "local_file_search_escape",
        lambda: check_skill_error("local_file_search", "local_file_search_escape", "E_PERMISSION_DENIED"),
    )

    run_b2_case(
        "file_reader_size_limit",
        "file_reader",
        "tool_input_file_reader_size_limit.json",
        "file_reader_size_limit",
        lambda: check_skill_error("file_reader", "file_reader_size_limit", "E_OUTPUT_TOO_LARGE"),
    )

    run_b2_case(
        "file_reader_allowed_roots",
        "file_reader",
        "tool_input_file_reader_allowed_roots_error.json",
        "file_reader_allowed_roots",
        lambda: check_skill_error("file_reader", "file_reader_allowed_roots", "E_PERMISSION_DENIED"),
    )

    run_b2_case(
        "read_and_convert_size_limit",
        "read_and_convert",
        "tool_input_read_and_convert_size_limit.json",
        "read_and_convert_size_limit",
        lambda: check_skill_error("read_and_convert", "read_and_convert_size_limit", "E_OUTPUT_TOO_LARGE"),
    )

    run_b2_case(
        "table_analyzer_size_limit",
        "table_analyzer",
        "tool_input_table_analyzer_size_limit.json",
        "table_analyzer_size_limit",
        lambda: check_skill_error("table_analyzer", "table_analyzer_size_limit", "E_OUTPUT_TOO_LARGE"),
    )

    run_b2_case(
        "local_file_search_size_limit",
        "local_file_search",
        "tool_input_local_file_search_size_limit.json",
        "local_file_search_size_limit",
        lambda: check_skill_error("local_file_search", "local_file_search_size_limit", "E_OUTPUT_TOO_LARGE"),
    )

    run_b2_case(
        "read_and_convert",
        "read_and_convert",
        "tool_input_read_and_convert.json",
        "read_and_convert",
        lambda: check_skill_success("read_and_convert", "read_and_convert"),
    )

    run_b2_case(
        "read_and_convert_error",
        "read_and_convert",
        "tool_input_read_and_convert_error.json",
        "read_and_convert_error",
        lambda: check_skill_error("read_and_convert", "read_and_convert_error", "E_UNSUPPORTED_FORMAT"),
    )

    run_b2_case(
        "code_executor_normal",
        "code_executor",
        "tool_input_code_executor.json",
        "code_executor_normal",
        lambda: check_skill_success("code_executor", "code_executor_normal"),
    )

    run_b2_case(
        "code_executor_sandbox",
        "code_executor",
        "tool_input_code_executor_sandbox_error.json",
        "code_executor_sandbox",
        lambda: check_skill_error("code_executor", "code_executor_sandbox", "E_SANDBOX_VIOLATION"),
    )

    run_b2_case(
        "code_executor_timeout",
        "code_executor",
        "tool_input_code_executor_timeout.json",
        "code_executor_timeout",
        lambda: check_skill_error("code_executor", "code_executor_timeout", "E_TIMEOUT"),
    )

    run_b2_case(
        "code_executor_output_large",
        "code_executor",
        "tool_input_code_executor_output_large.json",
        "code_executor_output_large",
        lambda: check_skill_error("code_executor", "code_executor_output_large", "E_OUTPUT_TOO_LARGE"),
    )

    b3_schema_case()

    b3_execute_case(
        name="b3_read_and_convert",
        tools_config="tools.yaml",
        tool_calls_file="b3_tool_call_read_and_convert_valid.json",
        out_subdir="b3_read_and_convert",
        expected_tool_status="success",
        expected_skill_status="success",
    )

    b3_execute_case(
        name="b3_code_executor_disabled",
        tools_config="tools.yaml",
        tool_calls_file="b3_tool_call_code_executor_valid.json",
        out_subdir="b3_code_executor_disabled",
        expected_tool_status="error",
        expected_skill_status="error",
        expected_error_code="E_SANDBOX_VIOLATION",
    )

    b3_execute_case(
        name="b3_code_executor_enabled",
        tools_config="tools_code_executor_enabled.yaml",
        tool_calls_file="b3_tool_call_code_executor_valid.json",
        out_subdir="b3_code_executor_enabled",
        expected_tool_status="success",
        expected_skill_status="success",
    )

    passed = sum(1 for r in results if r["passed"])
    failed = len(results) - passed
    summary = {
        "total": len(results),
        "passed": passed,
        "failed": failed,
        "all_passed": failed == 0,
        "results": results,
    }

    (OUT / "regression_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    md_lines = [
        "# B2 Final Regression Summary",
        "",
        f"- Total: {summary['total']}",
        f"- Passed: {summary['passed']}",
        f"- Failed: {summary['failed']}",
        f"- All passed: {summary['all_passed']}",
        "",
        "| Case | Passed | Reason |",
        "|---|---:|---|",
    ]
    for r in results:
        md_lines.append(f"| {r['name']} | {r['passed']} | {r['reason']} |")

    (OUT / "regression_report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(OUT / "regression_summary.json")
    print(OUT / "regression_report.md")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    return 0 if summary["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
