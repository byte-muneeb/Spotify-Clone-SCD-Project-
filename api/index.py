"""Vercel Python Serverless entrypoint exporting the FastAPI app."""

from pathlib import Path
import sys
import traceback

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

try:
    from backend.app.main import app  # noqa: E402
except Exception as _exc:  # pragma: no cover - Vercel startup diagnostics
    import json

    _err_payload = json.dumps(
        {
            "error_code": "VERCEL_STARTUP_ERROR",
            "exception": type(_exc).__name__,
            "message": str(_exc)[:300],
            "trace_tail": traceback.format_exc().splitlines()[-6:],
        }
    ).encode("utf-8")

    async def app(scope, receive, send):  # type: ignore[no-redef]
        if scope["type"] == "http":
            await send(
                {
                    "type": "http.response.start",
                    "status": 500,
                    "headers": [(b"content-type", b"application/json")],
                }
            )
            await send({"type": "http.response.body", "body": _err_payload})

__all__ = ["app"]
