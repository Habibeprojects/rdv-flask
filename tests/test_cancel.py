"""Annulation : T08-T13 et recherche par référence (cahier des charges)."""
from app.models import STATUS_CANCELLED, STATUS_CONFIRMED
from app.services.booking import book_slot
from app.services.slots import free_slots


def cancel_url(appt):
    return f"/rendez-vous/annuler/{appt.cancel_token}"


def test_T08_cancel_with_link_frees_the_slot(client, make_slot, booking_data, db):
    slot = make_slot()
    appt = book_slot(slot.id, **booking_data)
    assert slot not in free_slots()

    page = client.get(cancel_url(appt)).get_data(as_text=True)
    assert "Confirmer l'annulation" in page

    client.post(cancel_url(appt))
    db.session.refresh(appt)
    assert appt.status == STATUS_CANCELLED
    assert appt.cancelled_by == "client"
    assert appt.cancelled_at is not None
    assert slot in free_slots()


def test_get_request_never_cancels(client, make_slot, booking_data, db):
    appt = book_slot(make_slot().id, **booking_data)
    client.get(cancel_url(appt))
    db.session.refresh(appt)
    assert appt.status == STATUS_CONFIRMED


def test_T09_cancellation_email_is_sent(client, make_slot, booking_data, outbox, db):
    appt = book_slot(make_slot().id, **booking_data)
    outbox.clear()

    client.post(cancel_url(appt))
    assert len(outbox) == 1
    assert "Annulation" in outbox[0].subject
    assert appt.reference in outbox[0].body
    db.session.refresh(appt)
    assert appt.cancel_email_status == "sent"


def test_T10_second_cancellation_is_refused(client, make_slot, booking_data, outbox):
    appt = book_slot(make_slot().id, **booking_data)
    client.post(cancel_url(appt))
    outbox.clear()

    response = client.post(cancel_url(appt), follow_redirects=True)
    assert "déjà annulé" in response.get_data(as_text=True)
    assert outbox == []


def test_T11_unknown_token_returns_404(client):
    assert client.get("/rendez-vous/annuler/jeton-invente").status_code == 404
    assert client.post("/rendez-vous/annuler/jeton-invente").status_code == 404


def test_T12_client_cannot_cancel_less_than_two_hours_before(client, make_slot, booking_data, db):
    appt = book_slot(make_slot(hours_from_now=1.5).id, **booking_data)
    response = client.post(cancel_url(appt), follow_redirects=True)
    assert "Délai dépassé" in response.get_data(as_text=True)
    db.session.refresh(appt)
    assert appt.status == STATUS_CONFIRMED


def test_T13_slot_can_be_booked_again_after_cancellation(client, make_slot, booking_data, db):
    slot = make_slot()
    first = book_slot(slot.id, **booking_data)
    client.post(cancel_url(first))

    second = book_slot(slot.id, **{**booking_data, "email": "autre@example.com"})
    assert second.status == STATUS_CONFIRMED


def test_lookup_requires_reference_and_matching_email(client, make_slot, booking_data):
    appt = book_slot(make_slot().id, **booking_data)

    wrong = client.post("/mes-rendez-vous", data={"reference": appt.reference, "email": "intrus@example.com"})
    assert "Rendez-vous introuvable" in wrong.get_data(as_text=True)

    right = client.post("/mes-rendez-vous", data={"reference": appt.reference.lower(), "email": "SALMA@example.com"})
    html = right.get_data(as_text=True)
    assert appt.reference in html
    assert cancel_url(appt) in html
