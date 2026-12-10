from uuid import NAMESPACE_URL, uuid5

from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import FileResponse
from PIL import Image
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.deps import SessionDep, SettingsDep, StorageDep
from app.gemini_layers import layer_provider
from app.layers import Cutout, LayerEdit, LayerStyle, cut_product, items_for, png, read_layer, render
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
def asset_file(asset_id: str, session: SessionDep, storage: StorageDep, download: bool = False) -> FileResponse:
    asset = session.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found.")
    try:
        path = storage.path_for(asset.storage_key)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Asset not found.") from exc
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Asset not found.")
    return FileResponse(path, media_type=asset.mime_type, filename=path.name if download else None)


def _image(asset_id: str, session: SessionDep) -> Asset:
    asset = session.get(Asset, asset_id)
    if asset is None or asset.kind != "image":
        raise HTTPException(status_code=404, detail="Image not found.")
    return asset


@router.get("/assets/{asset_id}/layers")
def layer_document(asset_id: str, session: SessionDep, settings: SettingsDep) -> dict:
    asset = _image(asset_id, session)
    items = items_for(asset)
    return {
        "asset": AssetOut.model_validate(asset),
        "layers": [{"name": item["name"], **LayerStyle.model_validate(item).model_dump()} for item in items],
        "source_asset_id": (asset.layer_stack or {}).get("source_asset_id"),
        "can_decompose": layer_provider(settings) is not None,
    }


@router.post("/assets/{asset_id}/layer-preview")
def preview_layers(asset_id: str, body: LayerEdit, session: SessionDep, storage: StorageDep,
                   solo: int | None = None) -> Response:
    asset = _image(asset_id, session)
    try:
        preview = render(storage, items_for(asset), body.styles, preview=True, solo=solo)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(status_code=404, detail="Layer image unavailable.") from exc
    return Response(png(preview), media_type="image/png")


@router.post("/assets/{asset_id}/variants", response_model=AssetOut)
def save_variant(asset_id: str, body: LayerEdit, session: SessionDep, storage: StorageDep) -> AssetOut:
    source = _image(asset_id, session)
    items = items_for(source)
    if len(body.styles) != len(items):
        raise HTTPException(status_code=422, detail="The layer settings do not match this image.")
    variant_id = str(uuid5(NAMESPACE_URL, f"muse/variant/{source.id}/{body.model_dump_json()}"))
    existing = session.get(Asset, variant_id)
    if existing:
        return AssetOut.model_validate(existing)
    styled = [{**item, **style.model_dump()} for item, style in zip(items, body.styles)]
    try:
        image = render(storage, items, body.styles)
    except OSError as exc:
        raise HTTPException(status_code=404, detail="Layer image unavailable.") from exc
    return _save_version(session, storage, source, variant_id, image, styled)


@router.post("/assets/{asset_id}/cutout", response_model=AssetOut)
def make_cutout(asset_id: str, body: Cutout, session: SessionDep, storage: StorageDep) -> AssetOut:
    source = _image(asset_id, session)
    if len(items_for(source)) != 1:
        raise HTTPException(status_code=409, detail="This image already has separate layers.")
    variant_id = str(uuid5(NAMESPACE_URL, f"muse/cutout/{source.id}/{body.model_dump_json()}"))
    existing = session.get(Asset, variant_id)
    if existing:
        return AssetOut.model_validate(existing)
    try:
        image = read_layer(storage, source.storage_key)
        rasters = cut_product(image, body)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(status_code=404, detail="Source image unavailable.") from exc
    items = []
    for name, layer in zip(("Background", "Product"), rasters):
        key = f"assets/{source.campaign_id}/{variant_id}/{name}.png"
        storage.save(key, png(layer))
        items.append({"name": name, "key": key, **LayerStyle().model_dump()})
    return _save_version(session, storage, source, variant_id, image, items)


def _save_version(session: SessionDep, storage: StorageDep, source: Asset, variant_id: str,
                  image: Image.Image, items: list[dict]) -> AssetOut:
    key = f"assets/{source.campaign_id}/{variant_id}.png"
    storage.save(key, png(image))
    version = Asset(id=variant_id, campaign_id=source.campaign_id, kind="image", origin=source.origin,
                    storage_key=key, mime_type="image/png", width=image.width, height=image.height,
                    layer_stack={"source_asset_id": source.id, "items": items})
    session.add(version)
    try:
        session.flush()
    except IntegrityError:
        session.rollback()
        existing = session.get(Asset, variant_id)
        if existing is None:
            raise
        return AssetOut.model_validate(existing)
    session.refresh(version)
    return AssetOut.model_validate(version)
