"""HTTP surface for listing plugins and invoking sandboxed runs."""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.plugin_record import PluginRecord
from app.plugins.manager import PluginManager
from app.plugins.protocol import PluginRunRequest, PluginRunResult

router = APIRouter()


def _engine(request: Request):
    """Return the lifespan-bound PluginEngine or 503 if missing."""
    engine = getattr(request.app.state, "plugin_engine", None)
    if engine is None:
        raise HTTPException(status_code=503, detail="Plugin engine not initialized")
    return engine


def _manager(request: Request) -> PluginManager:
    """Build a PluginManager around the app-scoped PluginEngine."""
    return PluginManager(_engine(request))


@router.get("/")
async def list_plugins(request: Request, db: Session = Depends(get_db)) -> dict[str, object]:
    """List discovered plugins merged with registry enable/health fields."""
    eng = _engine(request)
    manifests = eng.discover()
    rows: list[dict[str, object]] = []
    for m in manifests:
        rec = db.scalar(select(PluginRecord).where(PluginRecord.plugin_id == m.plugin_id))
        enabled = rec.enabled if rec is not None else True
        item = m.model_dump()
        item["enabled"] = enabled
        item["last_health_at"] = (
            rec.last_health_at.isoformat() if rec is not None and rec.last_health_at else None
        )
        item["last_error"] = rec.last_error if rec is not None else None
        rows.append(item)
    return {"plugins": rows}


@router.post("/{plugin_id}/load")
async def load_plugin(
    plugin_id: str,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Register or enable a plugin after validating its on-disk manifest."""
    mgr = _manager(request)
    try:
        rec = mgr.load(db, plugin_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "plugin_id": rec.plugin_id,
        "enabled": rec.enabled,
        "last_health_at": rec.last_health_at.isoformat() if rec.last_health_at else None,
        "last_error": rec.last_error,
        "updated_at": rec.updated_at.isoformat() if rec.updated_at else None,
    }


@router.post("/{plugin_id}/unload")
async def unload_plugin(
    plugin_id: str,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Disable a registered plugin (must already exist in the registry)."""
    mgr = _manager(request)
    try:
        rec = mgr.unload(db, plugin_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "plugin_id": rec.plugin_id,
        "enabled": rec.enabled,
        "last_health_at": rec.last_health_at.isoformat() if rec.last_health_at else None,
        "last_error": rec.last_error,
        "updated_at": rec.updated_at.isoformat() if rec.updated_at else None,
    }


@router.post("/{plugin_id}/update")
async def update_plugin(
    plugin_id: str,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Re-scan manifest from disk and refresh stored metadata."""
    mgr = _manager(request)
    try:
        rec = mgr.update(db, plugin_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "plugin_id": rec.plugin_id,
        "enabled": rec.enabled,
        "config_json": rec.config_json,
        "last_health_at": rec.last_health_at.isoformat() if rec.last_health_at else None,
        "last_error": rec.last_error,
        "updated_at": rec.updated_at.isoformat() if rec.updated_at else None,
    }


@router.get("/{plugin_id}/health")
async def plugin_health(plugin_id: str, request: Request, db: Session = Depends(get_db)) -> dict[str, object]:
    """Return manifest health; updates last_health_at when a registry row exists."""
    mgr = _manager(request)
    return mgr.health_check(db, plugin_id)


@router.post("/{plugin_id}/run", response_model=PluginRunResult)
async def run_plugin(
    plugin_id: str,
    body: PluginRunRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> PluginRunResult:
    """Execute one plugin in a subprocess; core process stays up on plugin failure."""
    rec = db.scalar(select(PluginRecord).where(PluginRecord.plugin_id == plugin_id))
    if rec is not None and not rec.enabled:
        raise HTTPException(
            status_code=403,
            detail="Plugin is unloaded (disabled in registry)",
        )
    return _engine(request).run_plugin(plugin_id, body)
