"""Tests de l'étape 1 : base de données, règles des créneaux, accueil."""
from datetime import datetime, time, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import STATUS_CANCELLED, STATUS_CONFIRMED, Admin, Appointment, Slot
from app.services.slots import SlotError, create_series, free_slots
from app.utils import now_local


def make_slot(db, hours_from_now=24, minutes=30):
    start = now_local().replace(second=0) + timedelta(hours=hours_from_now)
    slot = Slot(start_at=start, end_at=start + timedelta(minutes=minutes))
    db.session.add(slot)
    db.session.commit()
    return slot


def make_appointment(db, slot, status=STATUS_CONFIRMED):
    appt = Appointment(
        slot=slot,
        reference=Appointment.new_reference(slot.start_at),
        cancel_token=Appointment.new_cancel_token(),
        full_name="Test Client",
        email="client@example.com",
        phone="0600000000",
        status=status,
    )
    db.session.add(appt)
    db.session.commit()
    return appt


def test_T05_second_confirmed_appointment_is_rejected_by_index(db):
    """RG01 / S01 : la base refuse 2 rendez-vous confirmés sur un créneau."""
    slot = make_slot(db)
    make_appointment(db, slot)
    with pytest.raises(IntegrityError):
        make_appointment(db, slot)


def test_T13_slot_can_be_booked_again_after_cancellation(db):
    """RG01 + RG08 : un rendez-vous annulé ne bloque plus le créneau."""
    slot = make_slot(db)
    first = make_appointment(db, slot)
    first.status = STATUS_CANCELLED
    db.session.commit()

    make_appointment(db, slot)  # ne lève pas d'erreur
    assert slot.is_booked
    assert len(slot.appointments) == 2


def test_free_slots_hides_booked_past_soon_and_inactive(db):
    """EF02, RG02, RG03 : seuls les créneaux réservables sont listés."""
    free = make_slot(db, hours_from_now=24)
    booked = make_slot(db, hours_from_now=25)
    make_appointment(db, booked)
    make_slot(db, hours_from_now=-2)            # passé
    make_slot(db, hours_from_now=0.5)           # moins de 1 h avant
    inactive = make_slot(db, hours_from_now=26)
    inactive.is_active = False
    db.session.commit()

    assert free_slots() == [free]


def test_T16_series_creates_six_slots_then_refuses_overlap(db):
    """EF17 + RG13 : 09:00-12:00 par 30 min = 6 créneaux ; chevauchement refusé."""
    day = now_local().date() + timedelta(days=2)
    slots = create_series(day, time(9, 0), time(12, 0), 30)
    assert len(slots) == 6

    with pytest.raises(SlotError):
        create_series(day, time(10, 15), time(10, 45), 30)
    assert db.session.query(Slot).count() == 6


def test_series_rejects_end_before_start(db):
    day = now_local().date() + timedelta(days=2)
    with pytest.raises(SlotError):
        create_series(day, time(12, 0), time(9, 0), 30)


def test_slot_end_must_follow_start_in_database(db):
    start = datetime(2030, 1, 1, 10, 0)
    db.session.add(Slot(start_at=start, end_at=start))
    with pytest.raises(IntegrityError):
        db.session.commit()


def test_reference_and_token_format():
    ref = Appointment.new_reference(datetime(2026, 12, 15, 9, 0))
    assert ref.startswith("RDV-20261215-") and len(ref) == 17
    assert len(Appointment.new_cancel_token()) >= 43


def test_admin_password_is_hashed(db):
    admin = Admin(email="admin@example.com")
    admin.set_password("motdepasse123")
    assert admin.password_hash != "motdepasse123"
    assert admin.check_password("motdepasse123")
    assert not admin.check_password("mauvais")


def test_home_page_shows_free_slot_count(client, db):
    make_slot(db)
    response = client.get("/")
    assert response.status_code == 200
    assert "1 créneau libre" in response.get_data(as_text=True)
