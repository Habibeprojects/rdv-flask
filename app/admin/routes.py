"""Espace administrateur (EF16-EF20). Tout le blueprint exige une connexion (RG14)."""
import time as clock
from collections import defaultdict, deque
from datetime import date, datetime, time, timedelta
from urllib.parse import urlsplit

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from ..extensions import db, login_manager
from ..forms import ActionForm, LoginForm, SlotSeriesForm
from ..models import (
    EMAIL_FAILED, STATUS_CANCELLED, STATUS_CONFIRMED, Admin, Appointment, Slot,
)
from ..services.booking import BookingError, cancel_appointment
from ..services.emails import send_cancellation, send_confirmation
from ..services.slots import SlotError, create_series, overlaps
from ..utils import now_local

bp = Blueprint("admin", __name__, url_prefix="/admin")

# S09 : au plus 5 tentatives de connexion par minute et par adresse IP.
# Compteur en mémoire : suffisant pour un seul processus (projet académique).
LOGIN_ATTEMPTS: dict[str, deque] = defaultdict(deque)
MAX_ATTEMPTS, WINDOW_SECONDS = 5, 60


@bp.before_request
def require_login():
    if request.endpoint != "admin.login" and not current_user.is_authenticated:
        return login_manager.unauthorized()


def _too_many_attempts(ip: str) -> bool:
    attempts = LOGIN_ATTEMPTS[ip]
    now = clock.monotonic()
    while attempts and now - attempts[0] > WINDOW_SECONDS:
        attempts.popleft()
    return len(attempts) >= MAX_ATTEMPTS


def _safe_next(target: str | None) -> str:
    """N'accepte qu'un chemin local pour éviter une redirection ouverte."""
    if target and urlsplit(target).netloc == "" and target.startswith("/") and not target.startswith("//"):
        return target
    return url_for("admin.dashboard")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        ip = request.remote_addr or "?"
        if _too_many_attempts(ip):
            flash("Trop de tentatives. Réessayez dans une minute.", "danger")
            return render_template("admin/login.html", form=form), 429
        admin = db.session.scalar(select(Admin).filter_by(email=form.email.data.strip().lower()))
        if admin and admin.check_password(form.password.data):
            LOGIN_ATTEMPTS.pop(ip, None)
            login_user(admin)
            return redirect(_safe_next(request.args.get("next")))
        LOGIN_ATTEMPTS[ip].append(clock.monotonic())
        flash("Identifiants incorrects.", "danger")  # message générique, sans dire lequel
    return render_template("admin/login.html", form=form)


@bp.post("/logout")
def logout():
    if ActionForm().validate_on_submit():
        logout_user()
        flash("Vous êtes déconnecté.", "info")
    return redirect(url_for("admin.login"))


@bp.get("")
def dashboard():
    """EF20 : compteurs et rendez-vous du jour."""
    count = lambda *where: db.session.scalar(select(func.count(Appointment.id)).where(*where))  # noqa: E731
    today = now_local().date()
    start, end = datetime.combine(today, time.min), datetime.combine(today, time.max)
    stats = {
        "total": count(),
        "confirmed": count(Appointment.status == STATUS_CONFIRMED),
        "cancelled": count(Appointment.status == STATUS_CANCELLED),
        "email_failed": count(
            (Appointment.confirm_email_status == EMAIL_FAILED) | (Appointment.cancel_email_status == EMAIL_FAILED)
        ),
    }
    todays = db.session.scalars(
        select(Appointment).join(Slot)
        .where(Appointment.status == STATUS_CONFIRMED, Slot.start_at.between(start, end))
        .order_by(Slot.start_at)
    ).all()
    return render_template("admin/dashboard.html", stats=stats, todays=todays, today=today)


@bp.route("/creneaux", methods=["GET", "POST"])
def slots():
    """EF17 : création d'un créneau ou d'une série ; EF18 : liste et actions."""
    form = SlotSeriesForm()
    if form.validate_on_submit():
        try:
            created = create_series(form.day.data, form.start.data, form.end.data, form.minutes.data)
        except SlotError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
        else:
            flash(f"{len(created)} créneau(x) créé(s).", "success")
            return redirect(url_for("admin.slots", date=form.day.data.isoformat()))

    selected = _parse_date(request.args.get("date"))
    query = select(Slot).options(selectinload(Slot.appointments)).order_by(Slot.start_at)
    if selected:
        query = query.where(Slot.start_at.between(datetime.combine(selected, time.min), datetime.combine(selected, time.max)))
    else:
        query = query.where(Slot.end_at >= now_local()).limit(200)
    slot_list = db.session.scalars(query).all()
    return render_template(
        "admin/slots.html", form=form, slots=slot_list, selected=selected, action_form=ActionForm()
    )


@bp.post("/creneaux/<int:slot_id>/toggle")
def toggle_slot(slot_id: int):
    slot = _get_or_404(Slot, slot_id)
    if ActionForm().validate_on_submit():
        if slot.is_active and slot.is_booked:
            flash("Créneau réservé : annulez d'abord le rendez-vous avant de le désactiver.", "warning")
        elif not slot.is_active and overlaps(slot.start_at, slot.end_at, exclude_id=slot.id):
            flash("Impossible de réactiver : un autre créneau actif chevauche cet horaire.", "warning")
        else:
            slot.is_active = not slot.is_active
            db.session.commit()
            flash("Créneau réactivé." if slot.is_active else "Créneau désactivé.", "success")
    return redirect(request.referrer or url_for("admin.slots"))


@bp.post("/creneaux/<int:slot_id>/supprimer")
def delete_slot(slot_id: int):
    slot = _get_or_404(Slot, slot_id)
    if ActionForm().validate_on_submit():
        if slot.appointments:
            # Un rendez-vous, même annulé, fait partie de l'historique (RG09)
            flash("Ce créneau a des rendez-vous (historique) : désactivez-le plutôt.", "warning")
        else:
            db.session.delete(slot)
            db.session.commit()
            flash("Créneau supprimé.", "success")
    return redirect(request.referrer or url_for("admin.slots"))


@bp.get("/rendez-vous")
def appointments():
    """EF19 : liste filtrée par statut et par date."""
    status = request.args.get("statut", "")
    selected = _parse_date(request.args.get("date"))
    query = select(Appointment).join(Slot).options(selectinload(Appointment.slot)).order_by(Slot.start_at.desc())
    if status in (STATUS_CONFIRMED, STATUS_CANCELLED):
        query = query.where(Appointment.status == status)
    if selected:
        query = query.where(Slot.start_at.between(datetime.combine(selected, time.min), datetime.combine(selected, time.max)))
    items = db.session.scalars(query.limit(300)).all()
    return render_template(
        "admin/appointments.html", items=items, status=status, selected=selected, action_form=ActionForm()
    )


@bp.post("/rendez-vous/<int:appt_id>/annuler")
def cancel(appt_id: int):
    appt = _get_or_404(Appointment, appt_id)
    if ActionForm().validate_on_submit():
        try:
            cancel_appointment(appt, by="admin")
        except BookingError as exc:
            flash(str(exc), "warning")
        else:
            flash(f"Rendez-vous {appt.reference} annulé, e-mail envoyé au client.", "success")
    return redirect(request.referrer or url_for("admin.appointments"))


@bp.post("/rendez-vous/<int:appt_id>/renvoyer-email")
def resend_email(appt_id: int):
    """RG12 : renvoyer un e-mail dont l'envoi a échoué."""
    appt = _get_or_404(Appointment, appt_id)
    if ActionForm().validate_on_submit():
        if appt.status == STATUS_CANCELLED:
            ok = send_cancellation(appt)
        else:
            ok = send_confirmation(appt)
        flash("E-mail renvoyé." if ok else "L'envoi a encore échoué. Vérifiez la configuration SMTP.",
              "success" if ok else "danger")
    return redirect(request.referrer or url_for("admin.appointments"))


def _get_or_404(model, obj_id: int):
    obj = db.session.get(model, obj_id)
    if obj is None:
        abort(404)
    return obj


def _parse_date(value: str | None) -> date | None:
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None
