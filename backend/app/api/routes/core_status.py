"""Core shell status for local operators (no auth)."""

from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/status")
async def core_status(request: Request) -> dict[str, object]:
    """Summarize bootstrap outcome: LM Studio reachability and config path."""
    shell = getattr(request.app.state, "core_shell", None)
    ai = getattr(request.app.state, "ai_client", None)
    lm_ok = getattr(request.app.state, "lm_studio_reachable", False)
    return {
        "lm_studio_reachable": lm_ok,
        "config_path": str(shell.config_path) if shell else None,
        "lm_studio_base_url": (
            (shell.file_config.get("lm_studio") or {}).get("base_url") if shell else None
        ),
        "chat_model": ai.chat_model if ai else None,
    }
