"""Administration et sécurité : T15-T19 (cahier des charges)."""
from datetime import timedelta

from app import create_app
from app.config import TestConfig
from app.extensions import db as _db
from app.extensions import mail
from app.models import EMAIL_FAILED, STATUS_CANCELLED, Slot
from app.services.booking import book_slot
from app.utils import now_local
from tests.conftest import ADMIN_EMAIL


def test_T15_admin_pages_require_login(client):
    for url in ["/admin", "/admin/creneaux", "/admin/rendez-vous"]:
        response = client.get(url)
        assert response.status_code == 302
        assert "/admin/login" in response.headers["Location"]


def test_wrong_password_gives_generic_message(client, admin_client):
    admin_client.post("/admin/logout")
    response = client.post("/admin/login", data={"email": ADMIN_EMAIL, "password": "faux"})
    assert "Identifiants incorrects." in response.get_data(as_text=True)


def test_login_is_rate_limited(client):
    for _ in range(5):
        client.post("/admin/login", data={"email": "x@example.com", "password": "faux"})
    response = client.post("/admin/login", data={"email": "x@example.com", "password": "faux"})
    assert response.status_code == 429


def test_dashboard_counts(admin_client, make_slot, booking_data):
    book_slot(make_slot().id, **booking_data)
    html = admin_client.get("/admin").get_data(as_text=True)
    assert "Rendez-vous au total" in html
    assert admin_client.get("/admin").status_code == 200


def test_T16_admin_creates_series_then_overlap_is_refused(admin_client, db):
    day = (now_local() + timedelta(days=3)).date().isoformat()
    admin_client.post("/admin/creneaux", data={"day": day, "start": "09:00", "end": "12:00", "minutes": 30})
    assert db.session.query(Slot).count() == 6

    response = admin_client.post(
        "/admin/creneaux", data={"day": day, "start": "10:15", "end": "10:45", "minutes": 30}
    )
    assert "Chevauchement détecté" in response.get_data(as_text=True)
    assert db.session.query(Slot).count() == 6


def test_T17_booked_slot_cannot_be_deleted_or_deactivated(admin_client, make_slot, booking_data, db):
    slot = make_slot()
    book_slot(slot.id, **booking_data)

    admin_client.post(f"/admin/creneaux/{slot.id}/supprimer")
    admin_client.post(f"/admin/creneaux/{slot.id}/toggle")
    db.session.refresh(slot)
    assert db.session.get(Slot, slot.id) is not None
    assert slot.is_active

    free = make_slot(hours_from_now=30)
    admin_client.post(f"/admin/creneaux/{free.id}/toggle")
    db.session.refresh(free)
    assert not free.is_active
    admin_client.post(f"/admin/creneaux/{free.id}/supprimer")
    assert db.session.get(Slot, free.id) is None


def test_T18_admin_cancellation_sends_email(admin_client, make_slot, booking_data, outbox, db):
    appt = book_slot(make_slot(hours_from_now=1.5).id, **booking_data)  # l'admin n'a pas de délai
    outbox.clear()

    admin_client.post(f"/admin/rendez-vous/{appt.id}/annuler")
    db.session.refresh(appt)
    assert appt.status == STATUS_CANCELLED
    assert appt.cancelled_by == "admin"
    assert len(outbox) == 1
    assert "par notre équipe" in outbox[0].body


def test_admin_can_resend_failed_email(admin_client, make_slot, booking_data, outbox, db, monkeypatch):
    real_send = mail.send
    monkeypatch.setattr(mail, "send", lambda msg: (_ for _ in ()).throw(OSError("SMTP")))
    appt = book_slot(make_slot().id, **booking_data)
    assert appt.confirm_email_status == EMAIL_FAILED
    assert "Renvoyer l'e-mail" in admin_client.get("/admin/rendez-vous").get_data(as_text=True)

    monkeypatch.setattr(mail, "send", real_send)
    admin_client.post(f"/admin/rendez-vous/{appt.id}/renvoyer-email")
    db.session.refresh(appt)
    assert appt.confirm_email_status == "sent"
    assert len(outbox) == 1


def test_appointments_filter_by_status(admin_client, make_slot, booking_data):
    kept = book_slot(make_slot().id, **booking_data)
    gone = book_slot(make_slot(hours_from_now=30).id, **{**booking_data, "email": "b@example.com"})
    admin_client.post(f"/admin/rendez-vous/{gone.id}/annuler")

    html = admin_client.get("/admin/rendez-vous?statut=cancelled").get_data(as_text=True)
    assert gone.reference in html and kept.reference not in html


def test_T19_post_without_csrf_token_is_rejected():
    class CsrfConfig(TestConfig):
        WTF_CSRF_ENABLED = True

    app = create_app(CsrfConfig)
    with app.app_context():
        _db.create_all()
        start = now_local() + timedelta(days=1)
        slot = Slot(start_at=start, end_at=start + timedelta(minutes=30))
        _db.session.add(slot)
        _db.session.commit()
        response = app.test_client().post(
            f"/reserver/{slot.id}",
            data={"full_name": "Test", "email": "t@example.com", "phone": "0600000000"},
        )
        assert response.status_code == 400
        assert "Formulaire expiré" in response.get_data(as_text=True)
        _db.drop_all()
