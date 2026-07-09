from __future__ import annotations


class SandboxViolationError(RuntimeError):
    """Raised when code execution violates sandbox rules."""


class OutputTooLargeError(RuntimeError):
    """Raised when a tool output exceeds the configured limit."""


class UnsupportedFormatError(ValueError):
    """Raised when a file or conversion format is not supported."""


class ValidationError(ValueError):
    """Raised when tool input arguments are invalid."""


def build_error(exc: Exception) -> dict:
    """
    Convert Python exceptions into the unified B2 Skill error format.

    Required output:
    {
        "code": "...",
        "type": "...",
        "message": "...",
        "retriable": false
    }
    """
    message = str(exc)
    lowered = message.lower()

    code = "E_RUNTIME"
    retriable = False

    if isinstance(exc, FileNotFoundError):
        code = "E_FILE_NOT_FOUND"
    elif isinstance(exc, PermissionError):
        code = "E_PERMISSION_DENIED"
    elif isinstance(exc, TimeoutError):
        code = "E_TIMEOUT"
        retriable = True
    elif isinstance(exc, SandboxViolationError):
        code = "E_SANDBOX_VIOLATION"
    elif isinstance(exc, OutputTooLargeError):
        code = "E_OUTPUT_TOO_LARGE"
    elif isinstance(exc, UnsupportedFormatError):
        code = "E_UNSUPPORTED_FORMAT"
    elif isinstance(exc, UnicodeDecodeError):
        code = "E_UNSUPPORTED_FORMAT"
    elif isinstance(exc, (ValueError, TypeError, ValidationError)):
        if "path escapes data root" in lowered or "permission" in lowered or "denied" in lowered:
            code = "E_PERMISSION_DENIED"
        elif (
            "target_format" in lowered
            or "only supports" in lowered
            or "unsupported file types" in lowered
            or "unsupported format" in lowered
            or "file format" in lowered
            or "decode" in lowered
        ):
            code = "E_UNSUPPORTED_FORMAT"
        elif "too large" in lowered or "output too large" in lowered:
            code = "E_OUTPUT_TOO_LARGE"
        else:
            code = "E_VALIDATION"
    elif isinstance(exc, OSError):
        if "temporarily unavailable" in lowered or "temporary" in lowered or "try again" in lowered:
            code = "E_IO_TRANSIENT"
            retriable = True
        elif "permission" in lowered or "denied" in lowered:
            code = "E_PERMISSION_DENIED"
        else:
            code = "E_RUNTIME"

    return {
        "code": code,
        "type": type(exc).__name__,
        "message": message,
        "retriable": retriable,
    }
