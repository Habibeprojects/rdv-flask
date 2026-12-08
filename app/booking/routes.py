"""Parcours client : créneaux, réservation, confirmation, annulation."""
from collections import OrderedDict
from datetime import date, timedelta

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for

from ..extensions import db
from ..forms import ActionForm, BookingForm, LookupForm
from ..models import EMAIL_SENT, STATUS_CANCELLED, Appointment, Slot
from ..services.booking import BookingError, book_slot, cancel_appointment, check_bookable, find_by_reference, find_by_token
from ..services.slots import upcoming_slots
from ..utils import now_local

bp = Blueprint("booking", __name__)


@bp.get("/creneaux")
def slots():
    """EF01-EF04 : créneaux des 14 prochains jours, filtrables par date."""
    selected = None
    if request.args.get("date"):
        try:
            selected = date.fromisoformat(request.args["date"])
        except ValueError:
            flash("Date invalide.", "warning")

    all_slots = upcoming_slots()
    days = OrderedDict()  # date -> nombre de créneaux libres
    today = now_local().date()
    for offset in range(current_app.config["DAYS_AHEAD"] + 1):
        days[today + timedelta(days=offset)] = 0
    for slot in all_slots:
        if not slot.is_booked and slot.start_at.date() in days:
            days[slot.start_at.date()] += 1

    shown = [s for s in all_slots if selected is None or s.start_at.date() == selected]
    grouped = OrderedDict()
    for slot in shown:
        grouped.setdefault(slot.start_at.date(), []).append(slot)

    return render_template("booking/slots.html", days=days, grouped=grouped, selected=selected)


@bp.route("/reserver/<int:slot_id>", methods=["GET", "POST"])
def book(slot_id: int):
    """EF05-EF10 : formulaire, validation, enregistrement, e-mail."""
    slot = db.session.get(Slot, slot_id)
    if slot is None:
        abort(404)
    try:
        check_bookable(slot)
    except BookingError as exc:
        flash(str(exc), "warning")
        return redirect(url_for("booking.slots", date=slot.start_at.date().isoformat()))

    form = BookingForm()
    if form.validate_on_submit():
        try:
            appt = book_slot(
                slot.id, form.full_name.data, form.email.data, form.phone.data, form.reason.data
            )
        except BookingError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("booking.slots", date=slot.start_at.date().isoformat()))
        # Seul le navigateur qui vient de réserver peut voir la page de confirmation
        session["last_booking"] = appt.reference
        return redirect(url_for("booking.confirmation", reference=appt.reference))

    return render_template("booking/book.html", form=form, slot=slot)


@bp.get("/confirmation/<reference>")
def confirmation(reference: str):
    """EF09 : récapitulatif après réservation."""
    if session.get("last_booking") != reference:
        abort(404)
    appt = db.session.scalar(db.select(Appointment).filter_by(reference=reference))
    if appt is None:
        abort(404)
    return render_template("booking/confirmation.html", appt=appt)


@bp.route("/mes-rendez-vous", methods=["GET", "POST"])
def lookup():
    """EF12 : retrouver un rendez-vous avec la référence + l'e-mail."""
    form = LookupForm()
    appt = None
    if form.validate_on_submit():
        appt = find_by_reference(form.reference.data, form.email.data)
        if appt is None:
            flash("Rendez-vous introuvable. Vérifiez la référence et l'adresse e-mail.", "warning")
    return render_template("booking/lookup.html", form=form, appt=appt, action_form=ActionForm())


@bp.route("/rendez-vous/annuler/<token>", methods=["GET", "POST"])
def cancel(token: str):
    """EF11, EF13-EF15 : annulation par le lien sécurisé (POST obligatoire)."""
    appt = find_by_token(token)
    if appt is None:
        abort(404)

    form = ActionForm()
    if request.method == "POST" and form.validate_on_submit():
        try:
            cancel_appointment(appt, by="client")
        except BookingError as exc:
            flash(str(exc), "warning")
        else:
            if appt.cancel_email_status == EMAIL_SENT:
                flash("Votre rendez-vous est annulé. Un e-mail de confirmation vous a été envoyé.", "success")
            else:
                flash("Votre rendez-vous est annulé. L'e-mail de confirmation n'a pas pu être envoyé.", "warning")
        return redirect(url_for("booking.cancel", token=token))

    return render_template(
        "booking/cancel.html", appt=appt, form=form, is_cancelled=appt.status == STATUS_CANCELLED
    )
