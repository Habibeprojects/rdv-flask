"""Service des créneaux : lecture des créneaux libres et création en série."""
from datetime import date, datetime, time, timedelta

from flask import current_app
from sqlalchemy import and_, exists, select
from sqlalchemy.orm import selectinload

from ..extensions import db
from ..models import STATUS_CONFIRMED, Appointment, Slot
from ..utils import now_local


class SlotError(ValueError):
    """Erreur métier sur les créneaux (message affichable à l'utilisateur)."""


def free_slots(day: date | None = None) -> list[Slot]:
    """Créneaux réservables (EF01, EF02, RG02, RG03).

    Libre = actif, sans rendez-vous confirmé, qui commence au moins
    BOOKING_MIN_NOTICE_HOURS après maintenant et dans les DAYS_AHEAD jours.
    """
    cfg = current_app.config
    now = now_local()
    earliest = now + timedelta(hours=cfg["BOOKING_MIN_NOTICE_HOURS"])
    latest = datetime.combine(now.date() + timedelta(days=cfg["DAYS_AHEAD"]), time.max)

    has_confirmed = exists().where(
        and_(Appointment.slot_id == Slot.id, Appointment.status == STATUS_CONFIRMED)
    )
    query = select(Slot).where(
        Slot.is_active.is_(True),
        ~has_confirmed,
        Slot.start_at >= earliest,
        Slot.start_at <= latest,
    )
    if day is not None:
        query = query.where(
            Slot.start_at >= datetime.combine(day, time.min),
            Slot.start_at <= datetime.combine(day, time.max),
        )
    return list(db.session.scalars(query.order_by(Slot.start_at)))


def upcoming_slots(day: date | None = None) -> list[Slot]:
    """Créneaux actifs à venir, libres ET réservés, pour la page publique.

    Les créneaux réservés sont affichés grisés, sans bouton (EF02).
    """
    cfg = current_app.config
    now = now_local()
    earliest = now + timedelta(hours=cfg["BOOKING_MIN_NOTICE_HOURS"])
    latest = datetime.combine(now.date() + timedelta(days=cfg["DAYS_AHEAD"]), time.max)
    query = (
        select(Slot)
        .options(selectinload(Slot.appointments))
        .where(Slot.is_active.is_(True), Slot.start_at >= earliest, Slot.start_at <= latest)
    )
    if day is not None:
        query = query.where(
            Slot.start_at >= datetime.combine(day, time.min),
            Slot.start_at <= datetime.combine(day, time.max),
        )
    return list(db.session.scalars(query.order_by(Slot.start_at)))


def overlaps(start_at: datetime, end_at: datetime, exclude_id: int | None = None) -> bool:
    """Vrai si un créneau actif chevauche [start_at, end_at[ (RG13)."""
    query = select(Slot.id).where(
        Slot.is_active.is_(True),
        Slot.start_at < end_at,
        Slot.end_at > start_at,
    )
    if exclude_id is not None:
        query = query.where(Slot.id != exclude_id)
    return db.session.scalar(query.limit(1)) is not None


def create_series(day: date, start: time, end: time, minutes: int) -> list[Slot]:
    """Crée les créneaux de `start` à `end` par pas de `minutes` (EF17).

    Ex. 09:00-12:00 par 30 min -> 6 créneaux. Refuse tout chevauchement
    (RG13) : rien n'est créé si un seul créneau chevauche l'existant.
    """
    if minutes <= 0:
        raise SlotError("La durée doit être positive.")
    first = datetime.combine(day, start)
    last = datetime.combine(day, end)
    if last <= first:
        raise SlotError("L'heure de fin doit suivre l'heure de début.")

    step = timedelta(minutes=minutes)
    slots = []
    cursor = first
    while cursor + step <= last:
        if overlaps(cursor, cursor + step):
            raise SlotError(
                f"Chevauchement détecté à {cursor:%d/%m/%Y %H:%M} : aucun créneau créé."
            )
        slots.append(Slot(start_at=cursor, end_at=cursor + step))
        cursor += step

    if not slots:
        raise SlotError("La plage est plus courte que la durée d'un créneau.")
    db.session.add_all(slots)
    db.session.commit()
    return slots
