from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import session_scope
from app.storage import LocalStorage


def current_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request) -> Generator[Session, None, None]:
    factory = request.app.state.session_factory
    if factory is None:
        raise HTTPException(status_code=503, detail="Database is not configured.")
    yield from session_scope(factory)


def get_storage(request: Request) -> LocalStorage:
    return request.app.state.storage


SettingsDep = Annotated[Settings, Depends(current_settings)]
SessionDep = Annotated[Session, Depends(get_db)]
StorageDep = Annotated[LocalStorage, Depends(get_storage)]
