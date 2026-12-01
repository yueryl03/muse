from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select

from app.deps import SessionDep, StorageDep
from app.models import Asset
from app.schemas import AssetOut

router = APIRouter(prefix="/v1")


@router.get("/assets", response_model=list[AssetOut])
def list_assets(session: SessionDep, campaign_id: str | None = None) -> list[AssetOut]:
    query = select(Asset).order_by(Asset.created_at.desc(), Asset.id)
    if campaign_id:
        query = query.where(Asset.campaign_id == campaign_id)
    rows = session.scalars(query).all()
    return [AssetOut.model_validate(row) for row in rows]


@router.get("/assets/{asset_id}/file")
def asset_file(asset_id: str, session: SessionDep, storage: StorageDep) -> FileResponse:
    asset = session.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found.")
    try:
        path = storage.path_for(asset.storage_key)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Asset not found.") from exc
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Asset not found.")
    return FileResponse(path, media_type=asset.mime_type)
