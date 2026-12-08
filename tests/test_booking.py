"""Affichage des créneaux et réservation : T01-T04, T06, T07, T14 (cahier des charges)."""
import pytest

from app.extensions import mail
from app.models import EMAIL_FAILED, EMAIL_SENT, STATUS_CONFIRMED, Appointment
from app.services.booking import BookingError, book_slot


def book(client, slot, data, follow=False):
    return client.post(f"/reserver/{slot.id}", data=data, follow_redirects=follow)


def test_T01_slots_page_shows_free_and_greys_booked(client, make_slot, booking_data):
    free = [make_slot(hours_from_now=24 + i) for i in range(3)]
    taken = make_slot(hours_from_now=30)
    book_slot(taken.id, **booking_data)

    html = client.get("/creneaux").get_data(as_text=True)
    assert html.count('class="slot slot-free"') == 3
    assert html.count('class="slot slot-taken"') == 1
    for slot in free:
        assert f"/reserver/{slot.id}" in html
    assert f"/reserver/{taken.id}" not in html


def test_slots_page_filters_by_date(client, make_slot):
    tomorrow = make_slot(hours_from_now=24)
    later = make_slot(hours_from_now=24 * 3)
    html = client.get(f"/creneaux?date={tomorrow.start_at.date().isoformat()}").get_data(as_text=True)
    assert f"/reserver/{tomorrow.id}" in html
    assert f"/reserver/{later.id}" not in html


def test_T02_valid_booking_is_saved_and_confirmed(client, make_slot, booking_data, db):
    slot = make_slot()
    response = book(client, slot, booking_data)

    appt = db.session.scalar(db.select(Appointment))
    assert appt.status == STATUS_CONFIRMED
    assert appt.reference.startswith(f"RDV-{slot.start_at:%Y%m%d}-")
    assert response.headers["Location"].endswith(f"/confirmation/{appt.reference}")

    page = client.get(f"/confirmation/{appt.reference}").get_data(as_text=True)
    assert appt.reference in page and "salma@example.com" in page


def test_T03_confirmation_email_is_sent(client, make_slot, booking_data, outbox, db):
    slot = make_slot()
    book(client, slot, booking_data)
    appt = db.session.scalar(db.select(Appointment))

    assert len(outbox) == 1
    msg = outbox[0]
    assert msg.recipients == ["salma@example.com"]
    assert appt.reference in msg.subject
    assert appt.reference in msg.body
    assert f"/rendez-vous/annuler/{appt.cancel_token}" in msg.body
    assert appt.confirm_email_status == EMAIL_SENT


def test_T04_booking_a_taken_slot_is_refused(client, make_slot, booking_data, outbox, db):
    slot = make_slot()
    book_slot(slot.id, **booking_data)
    outbox.clear()

    response = book(client, slot, {**booking_data, "email": "autre@example.com"}, follow=True)
    assert "vient d&#39;être réservé" in response.get_data(as_text=True)
    assert db.session.query(Appointment).count() == 1
    assert outbox == []


@pytest.mark.parametrize("hours", [-2, 0.5])
def test_T06_past_or_too_soon_slot_is_refused(client, make_slot, booking_data, db, hours):
    slot = make_slot(hours_from_now=hours)
    with pytest.raises(BookingError):
        book_slot(slot.id, **booking_data)
    book(client, slot, booking_data)
    assert db.session.query(Appointment).count() == 0


def test_inactive_slot_is_refused(make_slot, booking_data):
    slot = make_slot(active=False)
    with pytest.raises(BookingError):
        book_slot(slot.id, **booking_data)


@pytest.mark.parametrize("field, value, error", [
    ("email", "pas-un-email", "Adresse e-mail invalide."),
    ("full_name", "", "Le nom est obligatoire."),
    ("phone", "abc", "8 à 20 caractères"),
])
def test_T07_invalid_form_shows_errors_and_saves_nothing(client, make_slot, booking_data, db, field, value, error):
    slot = make_slot()
    response = book(client, slot, {**booking_data, field: value})
    assert response.status_code == 200
    assert error in response.get_data(as_text=True)
    assert db.session.query(Appointment).count() == 0


def test_RG05_limit_of_three_upcoming_appointments_per_email(make_slot, booking_data):
    for i in range(3):
        book_slot(make_slot(hours_from_now=24 + i).id, **booking_data)
    with pytest.raises(BookingError, match="déjà 3 rendez-vous"):
        book_slot(make_slot(hours_from_now=40).id, **{**booking_data, "email": "SALMA@example.com"})


def test_T14_smtp_failure_keeps_the_booking(client, make_slot, booking_data, db, monkeypatch):
    def broken_send(message):
        raise ConnectionRefusedError("SMTP indisponible")
    monkeypatch.setattr(mail, "send", broken_send)

    slot = make_slot()
    response = book(client, slot, booking_data, follow=True)
    appt = db.session.scalar(db.select(Appointment))
    assert appt.status == STATUS_CONFIRMED
    assert appt.confirm_email_status == EMAIL_FAILED
    assert "n'a pas pu être envoyé" in response.get_data(as_text=True)


def test_confirmation_page_is_private_to_the_booking_browser(app, client, make_slot, booking_data, db):
    slot = make_slot()
    book(client, slot, booking_data)
    appt = db.session.scalar(db.select(Appointment))

    other_browser = app.test_client()
    assert other_browser.get(f"/confirmation/{appt.reference}").status_code == 404
