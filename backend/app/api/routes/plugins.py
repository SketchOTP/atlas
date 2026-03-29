"""HTTP surface for listing plugins and invoking sandboxed runs."""

from fastapi import APIRouter, HTTPException, Request

from app.plugins.protocol import PluginRunRequest, PluginRunResult

router = APIRouter()


def _engine(request: Request):
    """Return the lifespan-bound PluginEngine or 503 if missing."""
    engine = getattr(request.app.state, "plugin_engine", None)
    if engine is None:
        raise HTTPException(status_code=503, detail="Plugin engine not initialized")
    return engine


@router.get("/")
async def list_plugins(request: Request) -> dict[str, object]:
    """List discovered plugins from `ATLAS_PLUGINS_ROOT`."""
    manifests = _engine(request).discover()
    return {"plugins": [m.model_dump() for m in manifests]}


@router.post("/{plugin_id}/run", response_model=PluginRunResult)
async def run_plugin(
    plugin_id: str,
    body: PluginRunRequest,
    request: Request,
) -> PluginRunResult:
    """Execute one plugin in a subprocess; core process stays up on plugin failure."""
    return _engine(request).run_plugin(plugin_id, body)
