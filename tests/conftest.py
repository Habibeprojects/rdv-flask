from datetime import timedelta

import pytest

from app import create_app
from app.admin.routes import LOGIN_ATTEMPTS
from app.config import TestConfig
from app.extensions import db as _db
from app.extensions import mail
from app.models import Admin, Slot
from app.utils import now_local

ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "test-password-123"


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        _db.create_all()
        LOGIN_ATTEMPTS.clear()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    return _db


@pytest.fixture
def outbox(app):
    """E-mails « envoyés » pendant le test (rien ne part réellement)."""
    with mail.record_messages() as messages:
        yield messages


@pytest.fixture
def make_slot(db):
    def factory(hours_from_now: float = 24, minutes: int = 30, active: bool = True) -> Slot:
        start = now_local().replace(second=0) + timedelta(hours=hours_from_now)
        slot = Slot(start_at=start, end_at=start + timedelta(minutes=minutes), is_active=active)
        db.session.add(slot)
        db.session.commit()
        return slot
    return factory


@pytest.fixture
def booking_data():
    return {
        "full_name": "Salma Benali",
        "email": "salma@example.com",
        "phone": "06 12 34 56 78",
        "reason": "Premier rendez-vous",
    }


@pytest.fixture
def admin_client(client, db):
    admin = Admin(email=ADMIN_EMAIL)
    admin.set_password(ADMIN_PASSWORD)
    db.session.add(admin)
    db.session.commit()
    client.post("/admin/login", data={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    return client
