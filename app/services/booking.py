"""Service de réservation et d'annulation : toutes les règles de gestion.

Les routes appellent ces fonctions ; elles ne contiennent aucune règle métier.
"""
from datetime import timedelta

from flask import current_app
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import EMAIL_PENDING, STATUS_CANCELLED, STATUS_CONFIRMED, Appointment, Slot
from ..utils import now_local
from .emails import send_cancellation, send_confirmation

SLOT_TAKEN = "Ce créneau vient d'être réservé. Merci d'en choisir un autre."


class BookingError(ValueError):
    """Erreur métier affichable à l'utilisateur."""


def check_bookable(slot: Slot | None) -> Slot:
    """RG02 + RG03 : actif, libre, et au moins N heures avant le début."""
    if slot is None:
        raise BookingError("Ce créneau n'existe pas.")
    if not slot.is_active:
        raise BookingError("Ce créneau n'est plus proposé.")
    min_notice = timedelta(hours=current_app.config["BOOKING_MIN_NOTICE_HOURS"])
    if slot.start_at < now_local() + min_notice:
        raise BookingError("Ce créneau est passé ou commence trop tôt pour être réservé.")
    if slot.is_booked:
        raise BookingError(SLOT_TAKEN)
    return slot


def _unique_reference(slot: Slot) -> str:
    while True:
        ref = Appointment.new_reference(slot.start_at)
        if not db.session.scalar(select(Appointment.id).filter_by(reference=ref)):
            return ref


def book_slot(slot_id: int, full_name: str, email: str, phone: str, reason: str | None = None) -> Appointment:
    """Réserve un créneau (EF07, EF08, EF10).

    1. vérifie les règles (RG02, RG03, RG05) ;
    2. enregistre le rendez-vous ; l'index unique partiel refuse un doublon
       même si deux requêtes arrivent au même moment (RG01, S01) ;
    3. envoie l'e-mail de confirmation, seulement après le commit (RG10).
    """
    slot = check_bookable(db.session.get(Slot, slot_id))
    email = email.strip().lower()

    # RG05 : limite de rendez-vous confirmés à venir par adresse e-mail
    active = db.session.scalar(
        select(func.count(Appointment.id))
        .join(Slot)
        .where(
            func.lower(Appointment.email) == email,
            Appointment.status == STATUS_CONFIRMED,
            Slot.start_at > now_local(),
        )
    )
    limit = current_app.config["MAX_ACTIVE_PER_EMAIL"]
    if active >= limit:
        raise BookingError(f"Vous avez déjà {limit} rendez-vous à venir avec cette adresse e-mail.")

    appt = Appointment(
        slot=slot,
        reference=_unique_reference(slot),
        cancel_token=Appointment.new_cancel_token(),
        full_name=full_name.strip(),
        email=email,
        phone=phone.strip(),
        reason=(reason or "").strip() or None,
        status=STATUS_CONFIRMED,
        confirm_email_status=EMAIL_PENDING,
    )
    db.session.add(appt)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise BookingError(SLOT_TAKEN)

    send_confirmation(appt)
    return appt


def cancel_appointment(appt: Appointment, by: str = "client") -> Appointment:
    """Annule un rendez-vous (EF13, EF14, EF15, EF19).

    RG07 : pas de double annulation. RG06 : le client doit annuler au moins
    N heures avant ; l'admin peut annuler à tout moment. Le créneau redevient
    libre automatiquement, car la disponibilité se déduit du statut (RG08).
    """
    if appt.status == STATUS_CANCELLED:
        raise BookingError("Ce rendez-vous est déjà annulé.")
    if by == "client":
        min_notice = timedelta(hours=current_app.config["CANCEL_MIN_NOTICE_HOURS"])
        if appt.slot.start_at < now_local() + min_notice:
            hours = current_app.config["CANCEL_MIN_NOTICE_HOURS"]
            raise BookingError(
                f"Délai dépassé : l'annulation en ligne est possible jusqu'à {hours} h avant. Contactez-nous."
            )

    appt.status = STATUS_CANCELLED
    appt.cancelled_by = by
    appt.cancelled_at = now_local()
    appt.cancel_email_status = EMAIL_PENDING
    db.session.commit()

    send_cancellation(appt)
    return appt


def find_by_reference(reference: str, email: str) -> Appointment | None:
    """EF12 : il faut la référence ET l'e-mail (S02)."""
    return db.session.scalar(
        select(Appointment).where(
            Appointment.reference == reference.strip().upper(),
            func.lower(Appointment.email) == email.strip().lower(),
        )
    )


def find_by_token(token: str) -> Appointment | None:
    return db.session.scalar(select(Appointment).filter_by(cancel_token=token))
