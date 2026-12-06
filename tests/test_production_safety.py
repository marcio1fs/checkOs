import asyncio
from datetime import datetime, timezone
from io import BytesIO

import pytest
from fastapi import HTTPException, UploadFile
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.datastructures import Headers

from app.core.database import Base
from app import models  # noqa: F401
from app.models.base import Company, Notification
from app.models.client import Client, Vehicle
from app.schemas.appointment import AppointmentCreate
from app.schemas.client import VehicleCreate, VehicleUpdate
from app.schemas.quote import QuoteCreate
from app.services.uploads import MAX_UPLOAD_BYTES, save_upload


class UserContext:
    id = 100
    company_id = 1

    @staticmethod
    def has(permission: str) -> bool:
        return True


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    with session_factory() as session:
        session.add_all([
            Company(id=1, name="Oficina A"),
            Company(id=2, name="Oficina B"),
        ])
        session.flush()
        session.add_all([
            Client(id=10, company_id=1, kind="PF", name="Cliente A"),
            Client(id=20, company_id=2, kind="PF", name="Cliente B"),
            Vehicle(id=30, company_id=1, client_id=10, plate="AAA0000"),
        ])
        session.commit()
        yield session
    engine.dispose()


def test_vehicle_creation_rejects_client_from_another_company(db: Session):
    from app.api.routes.clients import create_vehicle

    with pytest.raises(HTTPException) as error:
        create_vehicle(VehicleCreate(client_id=20), db, UserContext())

    assert error.value.status_code == 404


def test_vehicle_update_rejects_client_from_another_company(db: Session):
    from app.api.routes.clients import update_vehicle

    with pytest.raises(HTTPException) as error:
        update_vehicle(30, VehicleUpdate(client_id=20), db, UserContext())

    assert error.value.status_code == 404


def test_quote_creation_rejects_client_from_another_company(db: Session):
    from app.api.routes.quotes import create_quote

    with pytest.raises(HTTPException) as error:
        create_quote(QuoteCreate(client_id=20), db, UserContext())

    assert error.value.status_code == 404


def test_appointment_creation_rejects_client_from_another_company(db: Session):
    from app.api.routes.appointments import create_appointment

    payload = AppointmentCreate(
        client_id=20,
        service_desc="Revisão",
        start_at=datetime.now(timezone.utc),
    )
    with pytest.raises(HTTPException) as error:
        create_appointment(payload, db, UserContext())

    assert error.value.status_code == 404


def test_upload_rejects_content_type_mismatch(tmp_path):
    upload = UploadFile(
        filename="photo.png",
        file=BytesIO(b"not an image"),
        headers=Headers({"content-type": "image/png"}),
    )

    with pytest.raises(HTTPException) as error:
        asyncio.run(save_upload(upload, tmp_path))

    assert error.value.status_code == 415
    assert list(tmp_path.iterdir()) == []


def test_upload_rejects_files_over_size_limit(tmp_path):
    content = b"\x89PNG\r\n\x1a\n" + b"x" * MAX_UPLOAD_BYTES
    upload = UploadFile(
        filename="large.png",
        file=BytesIO(content),
        headers=Headers({"content-type": "image/png"}),
    )

    with pytest.raises(HTTPException) as error:
        asyncio.run(save_upload(upload, tmp_path))

    assert error.value.status_code == 413
    assert list(tmp_path.iterdir()) == []


def test_whatsapp_notification_is_not_marked_sent_without_provider(db: Session, monkeypatch):
    from app.services import notifications

    monkeypatch.setattr(notifications.settings, "whatsapp_enabled", False)
    notification = notifications.notify_whatsapp(db, 1, "5511999999999", "Teste")

    assert notification.is_sent is False
    assert notification.sent_at is None


def test_production_requires_explicit_jwt_secret():
    from pydantic import ValidationError

    from app.core.config import Settings

    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            database_url="postgresql+psycopg2://app:secret@db.example/checkos",
        )
