from __future__ import annotations

import ast
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from skills.common_errors import OutputTooLargeError, SandboxViolationError


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SANDBOX_ROOT = PROJECT_ROOT / "outputs" / "code_executor_sandbox"

BLOCKED_IMPORTS = {
    "os",
    "subprocess",
    "socket",
    "requests",
    "urllib",
    "http",
    "ftplib",
    "ssl",
    "shutil",
    "pathlib",
    "importlib",
    "sys",
    "builtins",
    "types",
    "ctypes",
    "multiprocessing",
    "inspect",
    "marshal",
    "pickle",
}

BLOCKED_CALLS = {
    "eval",
    "exec",
    "compile",
    "open",
    "input",
    "__import__",
    "breakpoint",
    "getattr",
    "setattr",
    "delattr",
    "globals",
    "locals",
    "vars",
}

SAFE_ENV = {
    "PYTHONNOUSERSITE": "1",
    "PYTHONDONTWRITEBYTECODE": "1",
}


def _validate_timeout(timeout_seconds: int | None) -> int:
    if timeout_seconds is None:
        return 3
    if not isinstance(timeout_seconds, int) or isinstance(timeout_seconds, bool):
        raise ValueError("timeout_seconds must be an integer")
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    return min(timeout_seconds, 3)


def _validate_max_output_chars(max_output_chars: int | None) -> int:
    if max_output_chars is None:
        return 8000
    if not isinstance(max_output_chars, int) or isinstance(max_output_chars, bool):
        raise ValueError("max_output_chars must be an integer")
    if max_output_chars <= 0:
        raise ValueError("max_output_chars must be positive")
    return min(max_output_chars, 8000)


def _module_root(name: str) -> str:
    return name.split(".", 1)[0]


def _call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        base = _call_name(node.value)
        return f"{base}.{node.attr}" if base else node.attr

    return ""


def _validate_code(code: str) -> None:
    if not isinstance(code, str) or not code.strip():
        raise ValueError("code must be a non-empty string")

    if len(code) > 12000:
        raise OutputTooLargeError("code is too large")

    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        raise ValueError(f"invalid Python syntax: {exc}") from exc

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = _module_root(alias.name)
                if root in BLOCKED_IMPORTS:
                    raise SandboxViolationError(
                        f"blocked import: {alias.name}"
                    )

        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            root = _module_root(module)

            if root in BLOCKED_IMPORTS:
                raise SandboxViolationError(
                    f"blocked import: {module}"
                )

        elif isinstance(node, ast.Call):
            name = _call_name(node.func)
            root = name.split(".", 1)[0]

            if name in BLOCKED_CALLS or root in BLOCKED_CALLS:
                raise SandboxViolationError(
                    f"blocked function call: {name}"
                )

            if (
                name.startswith("os.")
                or name.startswith("subprocess.")
                or name.startswith("socket.")
                or name.startswith("importlib.")
                or name.startswith("ctypes.")
            ):
                raise SandboxViolationError(
                    f"blocked dangerous call: {name}"
                )

        elif isinstance(node, ast.Name):
            if node.id.startswith("__"):
                raise SandboxViolationError(
                    f"dunder name access is not allowed: {node.id}"
                )

        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__"):
                raise SandboxViolationError(
                    f"dunder attribute access is not allowed: {node.attr}"
                )

        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            raise SandboxViolationError(
                "global/nonlocal statements are not allowed"
            )


def _truncate_output(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text

    raise OutputTooLargeError(
        f"tool output exceeds max_output_chars={limit}"
    )


def code_executor(
    code: str,
    timeout_seconds: int | None = 3,
    max_output_chars: int | None = 8000,
    *,
    output_dir: str | None = None,
) -> dict:
    """
    Execute restricted Python code in a local sandbox.

    This Skill is intended for advanced_tools only. It blocks dangerous
    imports, reflective builtins, dunder access, file access, process access
    and network-related operations. It also limits runtime and output size.

    This is a restricted course-project execution environment rather than
    a production-grade OS-level sandbox.
    """
    timeout = _validate_timeout(timeout_seconds)
    output_limit = _validate_max_output_chars(max_output_chars)
    _validate_code(code)

    if output_dir:
        sandbox_parent = (
            Path(output_dir).resolve() / "code_executor_sandbox"
        )
    else:
        sandbox_parent = DEFAULT_SANDBOX_ROOT.resolve()

    sandbox_parent.mkdir(parents=True, exist_ok=True)

    env = dict(SAFE_ENV)
    env["PATH"] = os.environ.get("PATH", "")

    with tempfile.TemporaryDirectory(
        prefix="run_",
        dir=str(sandbox_parent),
    ) as tmp:
        sandbox_dir = Path(tmp)
        script_path = sandbox_dir / "user_code.py"
        script_path.write_text(code, encoding="utf-8")

        try:
            completed = subprocess.run(
                [sys.executable, "-I", str(script_path)],
                cwd=str(sandbox_dir),
                env=env,
                text=True,
                capture_output=True,
                stdin=subprocess.DEVNULL,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError(
                f"code execution timed out after {timeout} seconds"
            ) from exc

    stdout = _truncate_output(completed.stdout or "", output_limit)
    stderr = _truncate_output(completed.stderr or "", output_limit)

    return {
        "stdout": stdout,
        "stderr": stderr,
        "exit_code": int(completed.returncode),
        "timeout": False,
        "sandboxed": True,
    }
